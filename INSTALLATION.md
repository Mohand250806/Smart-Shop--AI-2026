# SMART SHOP — Installation & Environment Configuration Guide

Follow these steps to configure and run SMART SHOP locally on Windows (PowerShell) or Linux/macOS.

---

## 1. Prerequisites

1. **Python 3.12+** (`python --version`)
2. **Node.js 18+ & npm** (`node --version`, `npm --version`)
3. **PostgreSQL 18** (`psql --version`, service running on `localhost:5432`)

---

## 2. Backend Installation (`backend/`)

### Create Virtual Environment & Install Dependencies

```powershell
cd "c:\Users\darsh\OneDrive\Desktop\SMART SHOP PROJECT\backend"
python -m venv .venv
.\.venv\Scripts\pip.exe install --upgrade pip
.\.venv\Scripts\pip.exe install -r requirements.txt
```

Installed backend libraries include:
- `fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`, `email-validator`
- `sqlalchemy>=2.0.36`, `psycopg[binary]>=3.2.3`, `alembic>=1.14.0`
- `pyjwt`, `bcrypt`, `httpx`, `python-dotenv`
- `groq`, `google-genai`, `youtube-transcript-api`, `pytest`

### Configure Backend Environment Variables (`backend/.env`)

Copy `backend/.env.example` to `backend/.env` (never commit `.env` files):

```powershell
copy .env.example .env
```

Or run the interactive PostgreSQL setup helper (never modifies existing PostgreSQL server passwords; connects with credentials you supply):

```powershell
.\.venv\Scripts\python.exe setup_env.py
```

### Reference Environment Variables (`backend/.env.example`)

| Variable | Default / Example Placeholder | Description |
| :--- | :--- | :--- |
| `APP_NAME` | `SMART SHOP` | API display title |
| `APP_ENV` | `development` | Environment label (`development` / `production`) |
| `DEBUG` | `true` | Enables HTTPS-only guest cookie bypass for `http://localhost`; set `false` in production HTTPS |
| `API_V1_PREFIX` | `/api/v1` | REST API base prefix |
| `DATABASE_URL` | `postgresql+psycopg://postgres:<password>@localhost:5432/smart_shop` | PostgreSQL 18 connection string |
| `SECRET_KEY` | `<64-char random string>` | HS256 JWT & guest-cookie signing secret (replace in production) |
| `ALGORITHM` | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | User access token lifetime in minutes |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Allowed frontend origins for CORS & cookies |
| `AI_PROVIDER` | `groq` | Primary LLM provider (`groq` or `gemini`) |
| `GROQ_API_KEY` | `""` | Groq API key (optional; deterministic fallback active if unset) |
| `GROQ_MODEL` | `openai/gpt-oss-120b` | Supported Groq production model |
| `GEMINI_API_KEY` | `""` | Google Gemini API key (secondary fallback / optional primary) |
| `GEMINI_MODEL` | `gemini-3.8-flash` | Supported Gemini Interactions API model |
| `PRODUCT_PROVIDER` | `database` | Product source: `database`, `serpapi`, or `rapidapi` |
| `PRODUCT_DATA_API_KEY` | `""` | SerpApi or RapidAPI key when external provider is enabled |
| `PRODUCT_API_HOST` | `real-time-product-search.p.rapidapi.com` | RapidAPI hostname |
| `DEFAULT_COUNTRY` | `in` | Store localization region code |
| `DEFAULT_CURRENCY` | `INR` | Default currency code |
| `YOUTUBE_API_KEY` | `""` | Official YouTube Data API v3 key |
| `YOUTUBE_CACHE_HOURS` | `24` | Database cache TTL (hours) for video review metadata |
| `REVIEW_ANALYSIS_VERSION` | `v1` | Bump to force re-evaluation of stored review sentiment cache |
| `RATE_LIMIT_REQUESTS_PER_MINUTE` | `60` | Sliding-window rate limit per IP/endpoint |
| `PRICE_SNAPSHOT_MIN_INTERVAL_MINUTES` | `60` | Duplicate-price snapshot suppression window |
| `PRICE_SNAPSHOT_SCHEDULER_ENABLED` | `false` | Opt-in background polling (`true` starts scheduler thread on server boot) |
| `BACKGROUND_JOB_INTERVAL_MINUTES` | `60` | Scheduler polling cadence when enabled |
| `OFFER_REFRESH_INTERVAL_MINUTES` | `120` | Periodic offer refresh interval metadata |

---

## 3. PostgreSQL 18 Database Creation, Migrations & Seeding

1. Ensure the `smart_shop` database exists in PostgreSQL 18:

```sql
CREATE DATABASE smart_shop;
```

2. Run all 4 Alembic migrations up to `head` (`0004_phase9_hub`):

```powershell
cd "c:\Users\darsh\OneDrive\Desktop\SMART SHOP PROJECT\backend"
.\.venv\Scripts\alembic.exe upgrade head
```

3. Seed the development reference catalog (idempotent; marks rows cleanly with `source_provider='database'` / `is_reference_seed=True`):

```powershell
.\.venv\Scripts\python.exe -m database.seed_dev
```

---

## 4. Frontend Installation (`frontend/`)

```powershell
cd "c:\Users\darsh\OneDrive\Desktop\SMART SHOP PROJECT\frontend"
npm install
copy .env.example .env
```

`frontend/.env.example`:
```env
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

---

## 5. Starting the Application Locally

Start Backend (Terminal 1):
```powershell
cd "c:\Users\darsh\OneDrive\Desktop\SMART SHOP PROJECT\backend"
.\.venv\Scripts\uvicorn.exe main:app --reload --port 8000
```

Start Frontend (Terminal 2):
```powershell
cd "c:\Users\darsh\OneDrive\Desktop\SMART SHOP PROJECT\frontend"
npm run dev
```

Verify connectivity:
- Open `http://localhost:5173`
- Check `/api/v1/health` (or `/about` page Telemetry card) to confirm `database.connected: true` and provider configuration status.
