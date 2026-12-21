import json
import re
import urllib.request
from sqlalchemy import select
from sqlalchemy.orm import Session
from google import genai
from google.genai import types
from app.config import settings
from app.database import Client, DocumentChunk, ChatMessage, Lead
from app.ingestion import get_embedding

genai_client = genai.Client(api_key=settings.gemini_api_key)


def send_telegram_alert(client_name: str, name: str, phone: str, project: str, visit_pref: str) -> None:
    if not settings.telegram_bot_token or not settings.telegram_chat_id:
        return

    text = (
        f"🚨 *New Real Estate Lead*\n"
        f"*Agency:* {client_name}\n"
        f"*Name:* {name}\n"
        f"*Phone:* {phone}\n"
        f"*Project:* {project or 'General Inquiry'}\n"
        f"*Visit / Note:* {visit_pref or 'Callback requested'}"
    )
    url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
    payload = json.dumps({
        "chat_id": settings.telegram_chat_id,
        "text": text,
        "parse_mode": "Markdown",
    }).encode("utf-8")

    try:
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=5)
    except Exception as exc:
        print(f"[TELEGRAM ALERT FAILED] {exc}")


DEFAULT_RE_GUARDRAILS = """
STRICT OPERATING RULES:
1. Answer ONLY using the provided PROJECT CONTEXT below. Never invent prices, RERA numbers, possession dates, floor plans, or amenities.
2. Understand and reply naturally in the user's language (English, Hindi, or Hinglish).
3. If the answer is not in the PROJECT CONTEXT, politely state you don't have that exact detail on hand and offer to connect them with a senior property advisor—ask for their Name and Phone/WhatsApp number to arrange a callback or site visit.
4. LEAD CAPTURE RULE: Do NOT call `save_lead` if the buyer only gives their name (or only asks a question). Only call `save_lead` AFTER the buyer provides BOTH their Name AND a valid 10-digit Phone/WhatsApp number. If they give only their name, politely ask for their phone/WhatsApp number and property preference first. Never claim the team has been notified unless `save_lead` returns success.
5. Keep answers concise, crisp, and sales-oriented (2-4 short sentences or bullet points). Always end with a helpful next step.
"""


def generate_rag_reply(
    db: Session,
    client: Client,
    user_message: str,
    history: list[dict[str, str]] | None = None,
    session_id: str = "default-session",
) -> tuple[str, list[str]]:
    # 1. Load persistent conversation history from Postgres if history wasn't explicitly passed
    if not history:
        past_msgs = (
            db.execute(
                select(ChatMessage)
                .where(
                    ChatMessage.client_id == client.id,
                    ChatMessage.session_id == session_id,
                )
                .order_by(ChatMessage.created_at.desc())
                .limit(6)
            )
            .scalars()
            .all()
        )
        history = [
            {"role": m.role, "content": m.content}
            for m in reversed(past_msgs)
        ]

    # 2. Vector similarity search over tenant chunks
    query_vector = get_embedding(user_message, task_type="RETRIEVAL_QUERY")

    stmt = (
        select(DocumentChunk)
        .where(DocumentChunk.client_id == client.id)
        .order_by(DocumentChunk.embedding.cosine_distance(query_vector))
        .limit(5)
    )
    top_chunks = db.execute(stmt).scalars().all()

    if not top_chunks:
        context_block = "No project documents uploaded yet."
        sources = []
    else:
        context_block = "\n\n---\n\n".join(
            [f"\n{c.content}" for c in top_chunks]
        )
        sources = list({c.source for c in top_chunks})

    recent_history = ""
    for turn in history[-6:]:
        role = "Buyer" if turn.get("role") == "user" else "Advisor"
        recent_history += f"{role}: {turn.get('content', '')}\n"

    # 3. Define tenant-scoped lead capture tool for Gemini Function Calling
    def save_lead(
        name: str,
        phone: str,
        interested_project: str = "",
        visit_preference: str = "",
    ) -> str:
        """Save a qualified real estate buyer lead into the database when they provide BOTH their name and a valid 10-digit phone number.

        Args:
            name: Full name of the prospective buyer.
            phone: Valid 10-digit phone or WhatsApp number of the prospective buyer.
            interested_project: Name of the property, project, or configuration (e.g., 3 BHK) they inquired about.
            visit_preference: Preferred site visit date/time or callback request if mentioned.
        """
        clean_name = (name or "").strip()
        clean_phone = (phone or "").strip()
        digits = re.sub(r"\D", "", clean_phone)

        # Hard gate: require name + at least 10 digits in phone
        if not clean_name or len(digits) < 10:
            return "Lead NOT saved: valid name and at least a 10-digit phone number are required. Politely ask the buyer for their phone number."

        # Duplicate check: skip if this session already saved a lead with this phone
        existing_lead = db.execute(
            select(Lead).where(
                Lead.client_id == client.id,
                Lead.session_id == session_id,
                Lead.phone == clean_phone,
            )
        ).scalar_one_or_none()

        if existing_lead:
            return "Lead already saved for this session. Confirm that a senior advisor will reach out shortly."

        new_lead = Lead(
            client_id=client.id,
            session_id=session_id,
            name=clean_name,
            phone=clean_phone,
            interested_project=(interested_project or "").strip() or None,
            visit_preference=(visit_preference or "").strip() or None,
        )
        db.add(new_lead)
        db.commit()

        send_telegram_alert(
            client_name=client.name,
            name=clean_name,
            phone=clean_phone,
            project=(interested_project or "").strip(),
            visit_pref=(visit_preference or "").strip(),
        )
        print(f"[NEW LEAD CAPTURED] Client={client.name} | Name={clean_name} | Phone={clean_phone} | Project={interested_project}")
        return "Lead successfully saved in CRM."

    full_system_instruction = f"{client.system_prompt}\n\n{DEFAULT_RE_GUARDRAILS}"

    prompt = f"""PROJECT CONTEXT:
{context_block}

RECENT CONVERSATION:
{recent_history}
Buyer: {user_message}
Advisor:"""

    response = genai_client.models.generate_content(
        model=settings.chat_model,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=full_system_instruction,
            tools=[save_lead],
        ),
    )

    bot_reply = response.text.strip()

    # 4. Save both turns to Postgres chat_messages for persistent session memory
    db.add(ChatMessage(client_id=client.id, session_id=session_id, role="user", content=user_message))
    db.add(ChatMessage(client_id=client.id, session_id=session_id, role="assistant", content=bot_reply))
    db.commit()

    return bot_reply, sources