# Real Estate AI Lead-Capture Agent — Complete Project Guide

A multi-tenant, RAG-powered AI property advisor built with **FastAPI**, **PostgreSQL (`pgvector`)**, **Google Gemini** (function calling + embeddings), and instant **Telegram** lead notifications. Designed to answer buyer inquiries 24/7 in English, Hindi, or Hinglish using only verified project data, capture qualified buyer leads, and ping sales teams in real time.

---

## Table of Contents
1. [Architecture & Tech Stack](#1-architecture--tech-stack)
2. [Current Project Status](#2-current-project-status)
3. [Project Structure](#3-project-structure)
4. [Prerequisites & Environment Variables (`.env`)](#4-prerequisites--environment-variables-env)
5. [Telegram Lead Alerts Setup (Beginner Friendly)](#5-telegram-lead-alerts-setup-beginner-friendly)
6. [Local Development Setup (Docker + Windows PowerShell)](#6-local-development-setup-docker--windows-powershell)
7. [Client Onboarding & Local Database Commands](#7-client-onboarding--local-database-commands)
8. [Testing Endpoints & Widget Locally](#8-testing-endpoints--widget-locally)
9. [Cloud Deployment Guide (Neon + Render + Vercel)](#9-cloud-deployment-guide-neon--render--vercel)
10. [Multi-Client Dynamic Widget Hosting (Zero Redeploys)](#10-multi-client-dynamic-widget-hosting-zero-redeploys)
11. [Dependencies (`requirements.txt`)](#11-dependencies-requirementstxt)
12. [Troubleshooting & Common Fixes](#12-troubleshooting--common-fixes)
13. [Security & Multi-Tenant Upgrade Notes](#13-security--multi-tenant-upgrade-notes)
14. [Business Model & Go-To-Market Roadmap](#14-business-model--go-to-market-roadmap)

---

## 1. Architecture & Tech Stack

| Layer | Technology | Hosting (Free Tier) | Role |
| :--- | :--- | :--- | :--- |
| **Frontend / Chat Widget** | Static HTML, CSS, JavaScript | **Vercel** | Storefront: serves `widget/demo.html` fast globally over HTTPS |
| **Backend API** | Python, FastAPI, Uvicorn, SQLAlchemy | **Render** (Web Service) | Engine: runs RAG, Gemini calls, lead saving, and Telegram pings |
| **Database & Vector Store** | PostgreSQL + `pgvector` | **Neon** (Serverless Postgres) | Memory: stores clients, embeddings, chat history, and leads |
| **AI & Embeddings** | Google Gemini API (`google-genai`) | Google AI Studio | Intelligence: grounded Q&A and `save_lead` function calling |
| **Real-Time Lead Alerts** | Telegram Bot API | Telegram | Notifications: pushes formatted buyer lead cards immediately |

### End-to-End Request Flow
```text
Buyer sends message in chat widget (Vercel)
        │
        ▼
FastAPI Backend /api/chat (Render)
        │
        ├── 1. Authenticates client via api_key (re_live_...)
        ├── 2. Fetches conversation history for session_id
        ├── 3. Runs pgvector similarity search scoped to client_id (Neon)
        ├── 4. Calls Google Gemini with strict real estate guardrails
        ├── 5. If Name + Phone shared → triggers save_lead() function call
        │       ├── Inserts Lead row into PostgreSQL (Neon)
        │       └── Fires instant push alert via Telegram Bot API
        ▼
Returns grounded reply to buyer (English / Hindi / Hinglish)
```

---

## 2. Current Project Status

- [x] FastAPI backend with multi-tenant `clients`, `document_chunks`, `chat_messages`, and `leads` tables
- [x] `pgvector` semantic similarity search scoped per `client_id`
- [x] Persistent conversation history per `session_id`
- [x] Strict real estate guardrails (no hallucinated prices, BHK sizes, or RERA dates)
- [x] Gemini function calling (`save_lead`) to capture Name, Phone, Project, and Visit Preference
- [x] Instant Telegram push notifications verified end-to-end
- [x] Client onboarding script (`scripts/onboard_client.py`) generating unique `re_live_...` keys
- [x] Cloud PostgreSQL (`pgvector`) project created on **Neon** (`re-ai-agent-db`, pooled string ready)
- [x] Dependencies updated with `psycopg[binary]>=3.2.0` for Python 3.14 compatibility
- [x] FastAPI backend deployed and live on **Render**
- [ ] Run `scripts/onboard_client.py` once pointed at Neon to create first cloud client key
- [ ] Update `widget/demo.html` to point to the live Render URL and deploy `widget/` on **Vercel**
- [ ] Record 3 custom 45-second prospect demos and start client outreach

---

## 3. Project Structure

```text
real-estate-ai-agent/
├── app/
│   ├── config.py          # Loads .env settings (Gemini, DB, Telegram)
│   ├── database.py        # SQLAlchemy models & init_db() with pgvector extension
│   ├── ingestion.py       # Document chunking & Gemini embedding generation
│   ├── main.py            # FastAPI routes (/api/chat, /api/leads, /docs)
│   └── rag_engine.py      # RAG retrieval, guardrails, save_lead, Telegram alert
├── scripts/
│   └── onboard_client.py  # Scrape/ingest a client website & generate re_live_... key
├── widget/
│   └── demo.html          # Floating chat widget demo (supports URL query params)
├── requirements.txt       # Python dependencies (Render + local compatible)
├── .env                   # Private secrets (NEVER commit to Git)
├── .gitignore             # Excludes .env, venv/, __pycache__/
└── README.md              # This complete guide
```

---

## 4. Prerequisites & Environment Variables (`.env`)

1. Install and open **Docker Desktop** (wait until the bottom-left status says **Engine running**) for local development.
2. Create a `.env` file in the root folder (`real-estate-ai-agent`):

```env
GEMINI_API_KEY=PASTE_YOUR_PRIVATE_GEMINI_KEY_HERE
DATABASE_URL=postgresql://admin:strongpassword123@localhost:5432/re_agent_db
TELEGRAM_BOT_TOKEN=PASTE_YOUR_TELEGRAM_BOT_TOKEN_HERE
TELEGRAM_CHAT_ID=PASTE_YOUR_NUMERIC_CHAT_ID_HERE
```

> **Cloud Switching:** When onboarding clients into **Neon**, temporarily comment out the `localhost` line with `#` and paste your Neon pooled connection string (`postgresql://...sslmode=require`) as `DATABASE_URL`. Switch it back afterward if you want to continue testing locally.

---

## 5. Telegram Lead Alerts Setup (Beginner Friendly)

Whenever a buyer shares their name and phone number in the chat widget, the AI saves the lead to PostgreSQL and immediately sends a push notification card to Telegram:

```text
🚨 New Real Estate Lead
Agency: 99 Acres
Name: Amit Singh
Phone: 9811223344
Project: 3 BHK
Visit / Note: Site visit
```

### Step 1: Create Your Telegram Bot (Get Your Bot Token)
1. Open Telegram (phone or desktop) and search for **`@BotFather`** (look for the blue verified checkmark).
2. Open the chat and send:
   ```text
   /newbot
   ```
3. Follow `@BotFather`'s two prompts:
   - **Display Name:** Any name (e.g., `Real Estate Lead Alerts`).
   - **Username:** Unique username ending in `bot` (e.g., `agrawal_re_leads_bot`).
4. Copy the **HTTP API Token** `@BotFather` gives you (format: `123456789:ABCdefGHIjklMNOpqrSTUvwxYZ`). Keep it private.

### Step 2: Activate the Bot & Find Your Chat ID
Telegram bots cannot message you until you message them first.
1. In `@BotFather`'s reply, click the **`t.me/<your_bot_username>`** link to open a chat with your new bot.
2. Click **Start** at the bottom of the screen (or send `Hi`).
3. Open this URL in your web browser (replace `<YOUR_BOT_TOKEN>` with your actual token, with **no slash** after `bot`):
   ```text
   https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates
   ```
4. Look for `"chat":{"id":...}` in the response and copy that number (for example, `1884320224`). That is your **Chat ID**.
   - *(If `"result": []` is empty, send `Hi` to your bot again in Telegram and refresh the browser page.)*

### Step 3: Add Credentials to `.env`
Add both values to `.env` and restart `uvicorn`:
```env
TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrSTUvwxYZ
TELEGRAM_CHAT_ID=1884320224
```

---

## 6. Local Development Setup (Docker + Windows PowerShell)

### Terminal 1 — Start Database & Backend API
Run these commands in order on first-time setup:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser -Force
docker compose up -d
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install "psycopg[binary]"
uvicorn app.main:app --reload --port 8000
```

*On subsequent runs after initial setup, you only need:*
```powershell
docker compose up -d
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000
```

---

## 7. Client Onboarding & Local Database Commands

Open a **second terminal tab (`+`)** whenever you want to onboard a new website/client or inspect the local Docker database.

### Activate Virtual Environment (Required Every Time)
```powershell
.\venv\Scripts\Activate.ps1
```

### Onboard a New Website or Client (Generates `re_live_...` API Key)
```powershell
python scripts/onboard_client.py
```

### Check All Onboarded Clients & Their `re_live_...` API Keys (Local Docker DB)
```powershell
docker exec -it re_ai_postgres psql -U admin -d re_agent_db -c "SELECT id, name, api_key FROM clients;"
```

### Delete All Onboarded Clients & Reset IDs (Local Docker DB)
```powershell
docker exec -it re_ai_postgres psql -U admin -d re_agent_db -c "TRUNCATE TABLE clients RESTART IDENTITY CASCADE;"
```

### Check All Onboarded Clients in Cloud Neon (SQL Query)
Run this inside the Neon SQL Editor or any connected Postgres client:
```sql
SELECT id, name, api_key FROM clients;
```

### Sample Demo Client Website
- **Name:** `99 Acres`
- **URL:** `https://www.99acres.com/property-in-delhi-ncr-ffid`

---

## 8. Testing Endpoints & Widget Locally

### Option A: Test via Swagger UI (`http://127.0.0.1:8000/docs`)
1. Open **`http://127.0.0.1:8000/docs`** in your browser.
2. Expand **`POST /api/chat`**, click **Try it out**, paste your generated `re_live_...` key, and execute:
   ```json
   {
     "api_key": "re_live_PASTE_YOUR_GENERATED_KEY_HERE",
     "message": "What properties, configurations, and prices are available?",
     "session_id": "test-session-01"
   }
   ```

### Option B: Test via Floating Chat Widget (`widget/demo.html`)
1. Paste your active `re_live_...` API key into `CLIENT_API_KEY` inside `widget/demo.html` and save (`Ctrl + S`).
2. Serve the `widget/` folder from a terminal tab:
   ```powershell
   python -m http.server 5500 --directory widget
   ```
3. Open **`http://127.0.0.1:5500/demo.html`**, ask a property question, and then send a test lead:
   > *"My name is Amit Singh, call me at 9811223344 for a 3 BHK site visit"*
4. **Verify:**
   - Instant **New Real Estate Lead** card arrives on Telegram.
   - Calling **`GET /api/leads`** in `http://127.0.0.1:8000/docs` with your `re_live_...` key returns the saved lead record.

---

## 9. Cloud Deployment Guide (Neon + Render + Vercel)

### Why Three Separate Free Platforms?
- **Vercel:** Optimized for static HTML/JS widgets and frontends on a global CDN (not native databases or long-running servers).
- **Render:** Built for persistent Python FastAPI servers (`uvicorn app.main:app`). Free tier gives 750 hrs/month with no credit card; spins down after 15 min idle (~30–60s cold start).
- **Neon:** Serverless PostgreSQL with native `pgvector` support. Does **not** expire after 30 days (unlike Render's free Postgres).

### Step 1: Database on Neon
1. Go to [neon.tech](https://neon.tech/) and sign up with GitHub.
2. Create a project named `re-ai-agent-db` in **`AWS Asia Pacific (Singapore) aws-ap-southeast-1`** (lowest latency to India).
3. Click **Just give me the connection strings** -> copy the **Pooled** connection string (`-pooler` in hostname, starting with `postgresql://...` and ending in `?sslmode=require`).

### Step 2: Push Code to GitHub
Ensure `.env` and `venv/` are listed inside `.gitignore`, then push:
```powershell
git add .
git commit -m "Add Telegram alerts and prepare cloud deployment"
git push origin main
```

### Step 3: Backend API on Render
1. Go to [render.com](https://render.com/) -> **New +** -> **Web Service** -> connect your GitHub repository.
2. Configure:
   - **Name:** `real-estate-ai-agent`
   - **Language:** `Python 3`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Instance Type:** **Free** ($0/month)
3. Add **Environment Variables**:
   - `DATABASE_URL` = *(Neon pooled connection string)*
   - `GEMINI_API_KEY` = *(Google AI Studio key)*
   - `TELEGRAM_BOT_TOKEN` = *(`@BotFather` token)*
   - `TELEGRAM_CHAT_ID` = *(your numeric Chat ID)*
4. Click **Create Web Service**. On boot, `init_db()` automatically executes `CREATE EXTENSION IF NOT EXISTS vector` and creates all tables in Neon.
5. Verify **`https://<your-service>.onrender.com/docs`** loads cleanly.

### Step 4: Onboard Your First Cloud Client Into Neon
1. Temporarily set `DATABASE_URL` in your local `.env` to your **Neon pooled connection string**.
2. Run:
   ```powershell
   .\venv\Scripts\Activate.ps1
   python scripts/onboard_client.py
   ```
3. Copy the newly generated cloud **`re_live_...`** key. *(Switch `.env` back to `localhost` afterward if desired.)*

### Step 5: Deploy Widget on Vercel
1. Update the API base URL in `widget/demo.html` from `http://127.0.0.1:8000` to `https://<your-service>.onrender.com` (no trailing slash).
2. Push to GitHub:
   ```powershell
   git add widget/demo.html
   git commit -m "Point widget to live Render backend"
   git push origin main
   ```
3. Go to [vercel.com](https://vercel.com/) -> **Add New** -> **Project** -> import your repository:
   - **Root Directory:** `widget`
   - **Framework Preset:** `Other`
   - Click **Deploy**.

---

## 10. Multi-Client Dynamic Widget Hosting (Zero Redeploys)

You do **not** need separate HTML files or separate Vercel deployments for every client. Host **one** `widget/demo.html` on Vercel and switch clients dynamically via URL query parameters.

### Code Snippet for `widget/demo.html`
Replace your hardcoded `CLIENT_API_KEY` with:
```javascript
const params = new URLSearchParams(window.location.search);
const CLIENT_API_KEY = params.get("key") || "re_live_YOUR_DEFAULT_FALLBACK_KEY";
const CLIENT_NAME = params.get("name") || "Property Advisor";

// Automatically updates the chat header if your header element has id="widget-title"
const titleEl = document.getElementById("widget-title");
if (titleEl) titleEl.textContent = CLIENT_NAME;
```

### Sharing Custom Demo Links
| Client Name | Onboarded API Key (`re_live_...`) | Live Demo Link |
| :--- | :--- | :--- |
| 99 Acres | `re_live_aaa111` | `https://<your-widget>.vercel.app/demo.html?key=re_live_aaa111&name=99+Acres` |
| XYZ Builders | `re_live_bbb222` | `https://<your-widget>.vercel.app/demo.html?key=re_live_bbb222&name=XYZ+Builders` |

Keep this mapping table in a private Google Sheet or Notion doc (never push client API keys to GitHub).

---

## 11. Dependencies (`requirements.txt`)

```text
fastapi>=0.135.0
uvicorn[standard]>=0.34.0
psycopg[binary]>=3.2.0
psycopg2-binary>=2.9.10
pgvector>=0.3.6
sqlalchemy>=2.0.36
google-genai>=1.5.0
beautifulsoup4>=4.12.3
requests>=2.32.3
pypdf>=5.1.0
pydantic-settings>=2.7.0
python-multipart>=0.0.20
```

---

## 12. Troubleshooting & Common Fixes

| Issue | Cause | Fix |
| :--- | :--- | :--- |
| `ModuleNotFoundError: No module named 'psycopg'` on Render | Render runs Python 3.14 and SQLAlchemy imports `psycopg` v3 instead of `psycopg2-binary`. | Ensure `psycopg[binary]>=3.2.0` is in `requirements.txt`, commit, and push to trigger a redeploy. |
| Neon connection parameter error on startup | Some driver versions reject `&channel_binding=require`. | Keep `?sslmode=require` and remove `&channel_binding=require` from `DATABASE_URL`. |
| Telegram `/getUpdates` returns `"result": []` | You haven't messaged the bot yet. | Click the `t.me/<bot_username>` link, press **Start** (or send `Hi`), and refresh the browser. |
| First cloud request takes ~30–60 seconds | Render Free Web Service sleeps after 15 minutes of inactivity. | Normal on free tier; upgrade to Render Starter ($7/month) once you land paying clients. |
| Telegram alert fails silently on special characters | Unescaped `_` or `*` in buyer/project names breaks Markdown parsing. | Send Telegram messages as plain text in `send_telegram_alert` (no `parse_mode`). |

---

## 13. Security & Multi-Tenant Upgrade Notes

- **Never commit `.env`** or paste live database passwords, Gemini keys, or Telegram tokens into public repositories.
- **Rotate exposed keys:** If a key is ever accidentally pasted in a public log or chat, regenerate it immediately in Google AI Studio / `@BotFather`.
- **Per-Client Telegram Routing (Next Upgrade):** Currently `TELEGRAM_CHAT_ID` is global in `.env` (ideal while testing and running solo demos). When serving multiple paying clients simultaneously:
  - **Quick zero-code option:** Create a dedicated Telegram group with the client's sales desk, add your bot to it, and use that group's Chat ID.
  - **Automated SaaS option:** Add a `telegram_chat_id` column to the `clients` table in `app/database.py` so leads route directly to each agency's Telegram (with yours as an optional CC/fallback).

---

## 14. Business Model & Go-To-Market Roadmap

Do **not** build admin dashboards, login portals, or WhatsApp Cloud API integrations before collecting revenue. Focus on live demos and direct outreach:

1. **Finish Cloud Setup (~15–20 min):** Onboard 1 client into Neon, deploy `widget/demo.html` on Vercel, and verify the live Telegram lead alert.
2. **Build 3 Tailored Live Demos:** Pick 3 active real estate agencies/builders (e.g., NCR/metro channel partners), run `python scripts/onboard_client.py` on their website URLs, and record a **45-second screen video** showing a real property Q&A + live Telegram lead alert.
3. **Outreach & Pricing Math (Path to ₹1,00,000/month):**
   - Pitch it as a **60-second instant buyer responder & site-visit capture system** that stops ad/website leads from going cold overnight.
   - **Pilot Offer:** ₹5,000–₹10,000 setup + first month to prove ROI quickly.
   - **Recurring Retainer:** ₹12,000–₹15,000/month per active agency (**7–8 paying agencies = ₹1,00,000+/month**).
   - **Target Pace:** 10–15 targeted DMs/calls per day with custom demo videos.