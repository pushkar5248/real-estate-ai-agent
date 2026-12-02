
import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader
from google import genai
from google.genai import types
from sqlalchemy.orm import Session
from app.config import settings
from app.database import DocumentChunk

genai_client = genai.Client(api_key=settings.gemini_api_key)

def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> list[str]:
    cleaned = " ".join(text.split())
    chunks = []
    start = 0
    while start < len(cleaned):
        end = start + chunk_size
        chunks.append(cleaned[start:end])
        start += chunk_size - overlap
    return [c for c in chunks if len(c.strip()) > 50]

def get_embedding(text: str, task_type: str = "RETRIEVAL_DOCUMENT") -> list[float]:
    response = genai_client.models.embed_content(
        model=settings.embedding_model,
        contents=text,
        config=types.EmbedContentConfig(
            task_type=task_type,
            output_dimensionality=settings.embedding_dim,
        ),
    )
    return response.embeddings[0].values

def scrape_website(url: str) -> str:
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    res = requests.get(url, headers=headers, timeout=15)
    res.raise_for_status()
    soup = BeautifulSoup(res.text, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    return soup.get_text(separator=" ", strip=True)

def extract_pdf_text(pdf_path: str) -> str:
    reader = PdfReader(pdf_path)
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages)

def ingest_source(db: Session, client_id, source_name: str, raw_text: str) -> int:
    chunks = chunk_text(raw_text)
    for chunk in chunks:
        vector = get_embedding(chunk, task_type="RETRIEVAL_DOCUMENT")
        db_chunk = DocumentChunk(
            client_id=client_id,
            source=source_name,
            content=chunk,
            embedding=vector,
        )
        db.add(db_chunk)
    db.commit()
    return len(chunks)