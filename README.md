# Prism

*"Every message, refracted into clarity."*

Prism processes raw customer messages and instantly breaks them into three components — just as a prism breaks white light into its spectrum: **Category**, **Sentiment**, and a professional **Auto-Reply**.

It returns all three in a single structured AI call, streams the reply in real time over Server-Sent Events, and is fully configurable from an admin panel (provider/model, API keys, prompt, reply style, categories, history).

---

## Features

- **One-call classification** — category, sentiment, and a tailored auto-reply per message.
- **Multi-provider AI** — Gemini, Groq, OpenRouter, and OpenAI; switch models live with no restart.
- **Real-time streaming** — category & sentiment arrive instantly, reply types out character by character via SSE.
- **Admin panel** (`/admin`) — model config, encrypted API keys (only last 4 shown), prompt customization, reply-style tuning, category toggle + drag-reorder, searchable history with CSV export, and a danger zone.
- **Dark / light mode** — default dark, custom prism/beam toggle icon, and a radial `clip-path` reveal animation.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python — FastAPI |
| Database | SQLite via SQLAlchemy |
| Real-time | Server-Sent Events (SSE) |
| Frontend | Vanilla HTML / CSS / JS |
| AI Providers | Gemini · Groq · OpenRouter · OpenAI |

---

## Setup Guide

### 1. Prerequisites

```
Python 3.10+
pip
A free API key from at least one provider:
  - Groq:   https://console.groq.com   (free, no card needed)
  - Gemini: https://aistudio.google.com (free tier)
```

### 2. Installation

```bash
git clone <repo>
cd prism
pip install -r requirements.txt
cp .env.example .env
```

### 3. Database Setup

No manual setup needed — SQLite DB is auto-created on first run. Tables are created automatically via SQLAlchemy on startup.

```bash
python backend/main.py
```

### 4. Add API Key

```
Open http://localhost:8000/admin
Go to "Model & API Configuration"
Paste your Groq or Gemini API key
Click Save, then Test Connection
Select your preferred model
```

### 5. Run

```bash
uvicorn backend.main:app --reload --port 8000
```

```
App:   http://localhost:8000
Admin: http://localhost:8000/admin
```

### 6. First Use

```
Type or paste any customer message in the left panel
Press Enter or click Analyze
Watch category and sentiment appear instantly
Watch the reply stream in real time
```

---

## Running notes

- **Run from the project root** (`prism/`) so the `backend` package imports resolve:
  - `python backend/main.py`, or
  - `uvicorn backend.main:app --reload --port 8000`
- **Encryption key** — API keys are encrypted at rest with Fernet. Set `PRISM_SECRET_KEY` in `.env` for a stable key; otherwise a key is generated and stored in `backend/.prism_secret` on first run.
- The SQLite file is created at `backend/prism.db` by default (configurable via `PRISM_DB_URL`).

---

## Project Structure

```
prism/
├── backend/
│   ├── main.py              # App entry point, mounts routers + frontend
│   ├── config.py            # Env vars, model catalogue, defaults
│   ├── database/            # models.py (tables) + crud.py (+ encryption)
│   ├── routes/              # messages.py (analyze/stream/history) + admin.py
│   ├── services/            # ai_router + per-provider clients + prompt_builder
│   └── utils/               # response_parser.py (robust JSON parsing)
├── frontend/
│   ├── index.html / admin.html
│   ├── css/                 # tokens, base, components, layout, theme, animations, admin
│   └── js/                  # app, admin, api, theme, stream + components/
├── .env.example
├── requirements.txt
└── README.md
```

---

## API Overview

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/analyze` | Full analysis (non-streaming) |
| `GET` | `/analyze/stream?message=` | SSE: `meta` → `token`… → `done` |
| `GET` | `/history` | List messages (filter: `search`, `category`, `sentiment`) |
| `GET` | `/admin/api/settings` | Load all settings |
| `PUT` | `/admin/api/settings` | Save settings |
| `PUT` | `/admin/api/categories` | Save category order + toggles |
| `POST` | `/admin/api/keys` | Save an encrypted provider key |
| `POST` | `/admin/api/test` | Test a provider connection |
| `GET` | `/admin/api/history/export` | Export history as CSV |
| `DELETE` | `/admin/api/history` | Clear all history |
```
