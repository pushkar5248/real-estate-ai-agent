import sys
import os
import secrets

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import init_db, SessionLocal, Client
from app.ingestion import scrape_website, extract_pdf_text, ingest_source

def onboard():
    init_db()
    db = SessionLocal()

    print("=== Onboard New Real Estate Client ===")
    name = input("Builder / Project Name (e.g., Shivalik Residency Agra): ").strip()
    website_url = input("Website URL to scrape (or press Enter to skip): ").strip()
    pdf_path = input("Local PDF brochure path (or press Enter to skip): ").strip().strip('"')

    api_key = f"re_live_{secrets.token_hex(16)}"
    system_prompt = (
        f"You are the official 24/7 AI Property Advisor for {name}. "
        f"Your goal is to help homebuyers with accurate details on configurations, pricing, amenities, RERA status, and site visits."
    )

    client = Client(name=name, api_key=api_key, system_prompt=system_prompt)
    db.add(client)
    db.commit()
    db.refresh(client)

    total_chunks = 0
    if website_url:
        print(f"Scraping {website_url}...")
        text = scrape_website(website_url)
        count = ingest_source(db, client.id, website_url, text)
        print(f"Ingested {count} chunks from website.")
        total_chunks += count

    if pdf_path and os.path.exists(pdf_path):
        print(f"Extracting PDF {pdf_path}...")
        text = extract_pdf_text(pdf_path)
        count = ingest_source(db, client.id, os.path.basename(pdf_path), text)
        print(f"Ingested {count} chunks from PDF.")
        total_chunks += count

    print("\nClient Onboarded Successfully!")
    print(f"Client Name : {client.name}")
    print(f"API Key     : {client.api_key}")
    print(f"Total Chunks: {total_chunks}")
    db.close()

if __name__ == "__main__":
    onboard()