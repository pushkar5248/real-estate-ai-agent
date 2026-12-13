from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from app.database import init_db, get_db, Client, Lead
from app.models import ChatRequest, ChatResponse
from app.rag_engine import generate_rag_reply


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Real Estate AI Receptionist API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"status": "ok", "docs": "/docs"}


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/api/chat", response_model=ChatResponse)
def chat_endpoint(payload: ChatRequest, db: Session = Depends(get_db)):
    client = db.query(Client).filter(Client.api_key == payload.api_key).first()
    if not client:
        raise HTTPException(status_code=401, detail="Invalid client API key")

    session_id = getattr(payload, "session_id", None) or "default-session"

    reply, sources = generate_rag_reply(
        db=db,
        client=client,
        user_message=payload.message,
        history=payload.history,
        session_id=session_id,
    )
    return ChatResponse(reply=reply, sources=sources)


@app.get("/api/leads")
def list_leads(api_key: str, db: Session = Depends(get_db)):
    client = db.query(Client).filter(Client.api_key == api_key).first()
    if not client:
        raise HTTPException(status_code=401, detail="Invalid client API key")

    leads = (
        db.query(Lead)
        .filter(Lead.client_id == client.id)
        .order_by(Lead.created_at.desc())
        .all()
    )
    return {
        "client": client.name,
        "total_leads": len(leads),
        "leads": [
            {
                "id": str(l.id),
                "name": l.name,
                "phone": l.phone,
                "interested_project": l.interested_project,
                "visit_preference": l.visit_preference,
                "session_id": l.session_id,
                "created_at": l.created_at.isoformat() if l.created_at else None,
            }
            for l in leads
        ],
    }