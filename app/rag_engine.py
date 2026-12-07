from sqlalchemy import select
from sqlalchemy.orm import Session
from google import genai
from google.genai import types
from app.config import settings
from app.database import Client, DocumentChunk
from app.ingestion import get_embedding

genai_client = genai.Client(api_key=settings.gemini_api_key)

DEFAULT_RE_GUARDRAILS = """
STRICT OPERATING RULES:
1. Answer ONLY using the provided PROJECT CONTEXT below. Never invent prices, RERA numbers, possession dates, floor plans, or amenities.
2. Understand and reply naturally in the user's language (English, Hindi, or Hinglish).
3. If the answer is not in the PROJECT CONTEXT, politely state you don't have that exact detail on hand and offer to connect them with a senior property advisor—ask for their Name and Phone/WhatsApp number to arrange a callback or site visit.
4. Keep answers concise, crisp, and sales-oriented (2-4 short sentences or bullet points). Always end with a helpful next step (e.g., asking if they want a site visit or brochure callback).
"""

def generate_rag_reply(
    db: Session,
    client: Client,
    user_message: str,
    history: list[dict[str, str]],
) -> tuple[str, list[str]]:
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
            temperature=0.2,
        ),
    )

    return response.text.strip(), sources