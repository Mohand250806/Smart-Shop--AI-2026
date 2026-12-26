# SMART SHOP — AI-Powered Universal Shopping Search and Comparison Platform

SMART SHOP is a full-stack AI shopping intelligence platform built with **React + Vite**, **FastAPI**, **SQLAlchemy**, **PostgreSQL 18**, **Groq API** (`openai/gpt-oss-120b`), **Google Gemini (`google-genai` / `gemini-3.8-flash`)**, and the **YouTube Data API**.

It combines multi-store product search and comparison, deterministic 0–100 deal scoring, historical price analytics, review sentiment and YouTube review intelligence, conversational shopping assistance, and PostgreSQL-backed wishlists, price alerts, notifications, offers, and refurbished product discovery inside a **Cyber Neon OLED** interface.

---

## Key Highlights

- **Universal Search & Multi-Store Price Comparison**: Keyword and natural-language query parsing across 14 shopping categories (`backend/services/search_nlp.py`), sorted store offers, and pluggable `database`, `serpapi`, and `rapidapi` product providers.
- **Dual-Provider AI Orchestration**: Groq primary inference (`openai/gpt-oss-120b`) with automatic Google Gemini fallback (`gemini-3.8-flash`) and deterministic grounded fallbacks when API keys are absent.
- **Full-Page AI Shopping Assistant (`/assistant`)**: Grounded multi-turn shopping conversations and product comparisons persisted per authenticated user (`user_id`) or signed `HttpOnly` guest cookie (`smart_shop_guest_session`).
- **Price Intelligence & Smart Shopping Score (0–100)**: Historical min/max/average analytics, 7/30/90/180-day trends, deduplicated snapshots, deterministic `BUY NOW` / `GOOD DEAL` / `WAIT` / `INSUFFICIENT DATA` verdicts, and an explainable 5-component score.
- **AI Review Intelligence & YouTube Integration**: Prompt-injection-isolated review sentiment classification (`Positive`, `Negative`, `Neutral`, `Mixed`, `Unknown`), aspect observations, YouTube metadata caching with quota protection, and honest transcript unavailability handling.
- **Persistent Shopping Hub**: PostgreSQL-synced Wishlist, store/target/drop% Price Alerts, deduplicated Notifications, Smart Offers Hub with expiry and coupon verification flags, and Refurbished product filtering with transparent missing-warranty disclosures.

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 18, Vite 5, React Router v6, Recharts, Lucide Icons, layered CSS3 tokens (Cyber Neon OLED) |
| **Backend** | Python 3.12, FastAPI, SQLAlchemy 2.0, Pydantic Settings, Alembic, `httpx`, `pyjwt`, `bcrypt` |
| **Database** | PostgreSQL 18 (production target; isolated SQLite `:memory:` for offline test suite) |
| **AI Providers** | `groq` SDK (primary, `openai/gpt-oss-120b`), `google-genai` Interactions API (secondary, `gemini-3.8-flash`) |
| **External APIs** | SerpApi Google Shopping adapter, RapidAPI Real-Time Product Search adapter, YouTube Data API v3, `youtube-transcript-api` |

---

## Architecture Overview

```text
SMART SHOP PROJECT/
├── backend/
│   ├── alembic/versions/       # 0001..0004 migrations (PostgreSQL 18 DDL)
│   ├── config/settings.py      # Env-driven Pydantic Settings (zero hardcoded secrets)
│   ├── database/               # SQLAlchemy engine/sessions & development catalog seeder
│   ├── models/                 # 14 domain ORM tables (user, store, product, chat)
│   ├── routes/                 # FastAPI routers mounted at /api/v1
│   ├── schemas/                # Strict Pydantic request/response validation schemas
│   ├── services/
│   │   ├── ai/                 # AIManager, Groq/Gemini providers, hardened prompts & JSON parser
│   │   ├── providers/          # BaseProductProvider, SerpApi, RapidAPI adapters
│   │   ├── catalog_service.py
│   │   ├── chatbot_service.py
│   │   ├── price_intelligence_service.py
│   │   ├── price_snapshot_service.py
│   │   ├── product_service.py
│   │   ├── recommendation_service.py
│   │   ├── review_intelligence_service.py
│   │   ├── scheduler_service.py
│   │   ├── scoring_service.py
│   │   ├── workspace_service.py
│   │   └── youtube_service.py
│   ├── tests/                  # 51 automated tests across Phases 1–10
│   └── utils/                  # Logging hygiene, rate limiting, bcrypt/JWT/cookie security
└── frontend/
    └── src/
        ├── components/         # Navbar, Footer, ProductCard, SmartScoreCard, ReviewIntelligenceSection, Modal, Loader
        ├── context/            # AuthContext, CompareContext, ToastContext, WorkspaceContext
        ├── pages/              # 11 full pages matching Cyber Neon OLED design
        ├── services/api.js     # Fetch API wrapper with credentials: 'include' & bearer auth
        └── styles/             # OLED pure black theme, mint/cyan/amber neon accents
```

---

## Screenshots & UI Routes

Live UI screenshots are not committed because local PostgreSQL authentication and optional external API keys await configuration in `backend/.env`. Once both servers are started locally, verify and capture screens across all 11 routes:

- `/` — Hero Search, Catalog Spotlight & Recommendation Explorer
- `/products` — Universal Search, NL Query Tags, Brand/Price/Rating Filters
- `/products/:id` — Multi-Store Prices, Smart Score Gauge, Buy Advisor, Price Chart, Review Intelligence & YouTube Reviews
- `/compare` — Side-by-Side Comparison Matrix
- `/assistant` — Full-Page AI Shopping Assistant & Persistent Chat History
- `/wishlist` — PostgreSQL Wishlist with Trends & Smart Shopping Scores
- `/price-tracker` — Target Price & Percentage-Drop Alert Monitor
- `/offers` — Smart Offers Hub & Refurbished Product Discovery
- `/notifications` — Paginated Notification Center
- `/profile` — JWT Sign In / Register & Budget Preferences
- `/about` — Live Telemetry (`/api/v1/health`) & Architecture Overview

---

## Quick Installation & Running Instructions

For detailed step-by-step instructions see [`INSTALLATION.md`](INSTALLATION.md).

### 1. Backend Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
copy .env.example .env
# Edit backend\.env with your PostgreSQL 18 DATABASE_URL and optional API keys
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\python.exe -m database.seed_dev
.\.venv\Scripts\uvicorn.exe main:app --reload --port 8000
```

### 2. Frontend Setup

```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```

Open `http://localhost:5173` in your browser. API documentation is served at `http://localhost:8000/docs`.

---

## Documentation Index

- [`INSTALLATION.md`](INSTALLATION.md) — Python, Node.js, PostgreSQL 18, migrations, seeding & environment setup
- [`FEATURES.md`](FEATURES.md) — Complete feature breakdown across Phases 1–10
- [`API_DOCUMENTATION.md`](API_DOCUMENTATION.md) — Every FastAPI endpoint, parameter, auth requirement & error format
- [`DATABASE_DOCUMENTATION.md`](DATABASE_DOCUMENTATION.md) — All 14 PostgreSQL tables, relationships, constraints & migrations
- [`TESTING.md`](TESTING.md) — Automated test results (`51 passed`), Vite build status & live credential boundaries
