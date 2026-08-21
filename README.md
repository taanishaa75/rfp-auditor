# Intelligent RFP Risk & Compliance Auditor

An AI-powered tool that reads a raw RFP (Request for Proposal) document and instantly surfaces
budget constraints, delivery timelines, penalty clauses, and required tech skills — then scores
overall compliance risk (0–100%) and generates AI mitigation recommendations. Built to replace the
days consulting teams currently spend manually cross-checking bid requirements.

![Dashboard screenshot](docs/screenshot-dashboard.png)

## How it works

1. **Upload** — drop a `.pdf`/`.txt` RFP or paste requirements text into the React dashboard.
2. **Extraction** — FastAPI sends the text to **Gemini** with a strict JSON response schema,
   extracting budget constraints, delivery timelines, penalty clauses, and required tech skills.
   If no `GEMINI_API_KEY` is configured (or the call fails), the backend transparently falls back
   to a built-in offline heuristic extractor, so the app is always demoable.
3. **Scoring** — a deterministic risk engine (`app/services/risk_engine.py`) turns the extracted
   fields into a 0–100 compliance risk score, a risk level (low/medium/high/critical), per-item
   high-risk flags with reasons, and prioritized mitigation recommendations.
4. **Storage** — the RFP, its extracted requirements, and recommendations are persisted to
   **PostgreSQL**.
5. **Dashboard** — a React UI displays the risk score badge, a sortable requirements table with
   flagged high-risk clauses, and the AI-generated mitigation recommendations panel, plus history
   of previously analyzed RFPs.

## Architecture

```
┌──────────────┐      multipart/JSON       ┌──────────────────┐        SQL        ┌──────────────┐
│ React + Vite │ ────────────────────────▶ │     FastAPI       │ ────────────────▶ │  PostgreSQL  │
│  Dashboard   │ ◀──────────────────────── │  (backend/app)     │ ◀──────────────── │              │
└──────────────┘         JSON               └─────────┬─────────┘                  └──────────────┘
                                                       │
                                             ┌─────────▼─────────┐
                                             │  Gemini API        │
                                             │  (strict JSON      │
                                             │   schema prompt)    │
                                             │  falls back to      │
                                             │  offline heuristic  │
                                             │  extractor          │
                                             └─────────────────────┘
```

## Tech stack

- **Backend**: FastAPI, SQLAlchemy, Pydantic, `google-genai` (Gemini SDK), pypdf
- **Database**: PostgreSQL 16
- **Frontend**: React 18, Vite, Tailwind CSS, Axios
- **Infra**: Docker Compose (db + backend + frontend)

## Data model

| Table                         | Purpose                                                             |
| ------------------------------ | -------------------------------------------------------------------- |
| `rfp_documents`                | One row per uploaded/pasted RFP: title, raw text, overall risk score, risk level, summary |
| `extracted_requirements`       | One row per extracted budget/timeline/penalty/skill item, with `is_high_risk`, `risk_reason`, `risk_weight` |
| `mitigation_recommendations`   | AI-generated recommendation text per high-risk item, with priority  |

See [`db/init.sql`](db/init.sql) for the full schema (also auto-created by SQLAlchemy on backend startup).

## Risk scoring model

Each extracted item earns a risk weight; categories are capped and combined into a single 0–100
score (see `backend/app/services/risk_engine.py` for the exact logic):

- **Penalty clauses** (cap 45): high-severity liquidated-damages/termination clauses score highest.
- **Budget constraints** (cap 35): ambiguous or unstated budgets are flagged.
- **Delivery timelines** (cap 30): unusually tight windows (≤30 days) are flagged.
- **Tech skills** (cap 20): niche/hard-to-source skills (e.g. FedRAMP, Kubernetes, LLM) are flagged.

`score >= 75` → critical, `>= 50` → high, `>= 25` → medium, else low.

## Running locally

### Option A — Docker Compose (recommended)

```bash
cp .env.example .env          # optionally add your GEMINI_API_KEY
docker compose up --build
```

- Frontend: http://localhost:5173
- Backend API docs: http://localhost:8000/docs
- Postgres: localhost:5432 (user `rfp_user` / db `rfp_auditor`)

### Option B — Run natively

```bash
# 1. Postgres
createdb rfp_auditor   # or use your own Postgres instance

# 2. Backend
cd backend
pip install -r requirements.txt
export DATABASE_URL="postgresql+psycopg2://rfp_user:rfp_password@localhost:5432/rfp_auditor"
export GEMINI_API_KEY="..."   # optional — omit to run in offline heuristic mode
uvicorn app.main:app --reload

# 3. Frontend
cd frontend
npm install
npm run dev
```

Try it immediately with the included sample RFP at [`samples/sample_rfp.txt`](samples/sample_rfp.txt) —
either paste its contents into the "Paste text" tab, or upload the file directly.

## Gemini API key

Get a key from [Google AI Studio](https://aistudio.google.com/apikey) and set `GEMINI_API_KEY`
(in `.env` for Docker, or as an environment variable for native runs). Without a key, the app
automatically uses a built-in offline heuristic extractor (regex + keyword rules over the actual
uploaded text — not canned data) so every code path is fully testable without any external API
calls or cost.

## API endpoints

| Method | Path                    | Description                                  |
| ------ | ----------------------- | --------------------------------------------- |
| POST   | `/api/rfp/upload`       | Upload a PDF/text file for analysis           |
| POST   | `/api/rfp/upload-text`  | Submit pasted RFP text for analysis           |
| GET    | `/api/rfp`              | List all analyzed RFPs (summary view)         |
| GET    | `/api/rfp/{id}`         | Full detail: requirements + recommendations   |
| DELETE | `/api/rfp/{id}`         | Delete an analyzed RFP                        |
| GET    | `/api/health`           | Health check + whether running in mock mode   |

Interactive Swagger docs are available at `/docs` whenever the backend is running.

## Project structure

```
rfp-auditor/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI app entrypoint
│   │   ├── config.py               # env-based settings
│   │   ├── database.py             # SQLAlchemy engine/session
│   │   ├── models/rfp.py           # SQLAlchemy models
│   │   ├── schemas/rfp.py          # Pydantic response schemas
│   │   ├── routers/rfp.py          # API endpoints
│   │   └── services/
│   │       ├── file_parser.py      # PDF/text extraction from uploads
│   │       ├── gemini_extractor.py # Gemini call + strict JSON schema
│   │       ├── mock_extractor.py   # Offline heuristic fallback
│   │       └── risk_engine.py      # Risk scoring + recommendations
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── api.js
│   │   └── components/             # UploadPanel, RiskBadge, RequirementsTable, RecommendationsPanel, RfpHistoryList
│   └── Dockerfile
├── db/init.sql                     # Reference SQL schema
├── samples/sample_rfp.txt          # Demo RFP for quick testing
├── docker-compose.yml
└── README.md
```

## Notes / next steps

- The offline heuristic extractor is a genuine fallback (runs regex/keyword rules on the real
  input), not static mock data — the app is fully demoable with zero API cost.
- Recommendations are generated deterministically from risk rules; swapping in a second Gemini
  call for free-text recommendation narratives would be a natural enhancement.
- No background schedulers or queues — extraction happens synchronously in the upload request,
  keeping the architecture intentionally simple for a fast build/demo cycle.
