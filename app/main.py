from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from app.database import init_db, get_db, Client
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

    reply, sources = generate_rag_reply(
        db=db,
        client=client,
        user_message=payload.message,
        history=payload.history,
    )
    return ChatResponse(reply=reply, sources=sources)