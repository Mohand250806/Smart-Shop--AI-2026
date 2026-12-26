# SMART SHOP — Testing & Verification Guide

---

## 1. Automated Verification Commands

### Backend Test Suite (`SQLite :memory:` + Mocked External APIs)

```powershell
cd "c:\Users\darsh\OneDrive\Desktop\SMART SHOP PROJECT\backend"
.\.venv\Scripts\pytest.exe -v
```

**Latest Observed Result**: **`51 passed in 18.72s`** (`0 failed`, `0 skipped`).

### Test Coverage Breakdown (`backend/tests/`)

| Test File | Scope Covered |
| :--- | :--- |
| `test_phase1_health.py` | Root `/`, `/api/v1/health`, safe non-secret config output |
| `test_phase2_db_auth.py` | All 14 ORM tables, unique/check constraints, JWT auth register/login/profile, DB catalog routes, Alembic PostgreSQL SQL compilation |
| `test_phase4_search_compare.py` | NL query parser, universal search filters/sorting, store comparison, SerpApi/RapidAPI mocked adapters & unconfigured fallback |
| `test_phase5_ai.py` | JSON fence/payload parser, Groq->Gemini automatic failover, AI status/verify/explain/compare routes |
| `test_phase6_chat_recommendations.py` | Chat lifecycle, conversation ownership, recommendation scoring, provider fallback, DB operational error 503 handler |
| `test_phase7_intelligence_security.py` | Historical metrics, 7/30/90/180d windows, insufficient-history honesty, 5 trend bands, `BUY NOW`/`GOOD DEAL`/`WAIT`, snapshot dedup, mocked SerpApi capture & failure preservation, Smart Score 5-component breakdown, guest cookie isolation & forged JWT/body tamper checks, Alembic `0002` DDL |
| `test_phase8_reviews_youtube.py` | Review deduplication & omitted author/verified honesty, pagination/filtering, text-over-rating classification across all 5 labels, prompt-injection defense, Groq->Gemini review fallback & invalid JSON fallback, analysis caching, empty review handling, mocked YouTube search/statistics/cache/quota error preservation, unavailable vs authorized transcript analysis, Alembic `0003` DDL |
| `test_phase9_shopping_hub.py` | Auth/guest wishlist isolation & 409 dedup, price alert edit/pause/resume/trigger/out-of-stock safety, deduplicated notification read/mark-all-read/delete/ownership, offer expiry/sorting/refresh error preservation, refurbished missing-warranty disclosure, scheduler lock & isolated session cycle, Alembic `0004` DDL |
| `test_phase10_security_audit.py` | Guest JWT rejection in bearer headers, malformed JWT `sub` handling (`401`), `javascript:`/`data:` URL sanitization across catalog/offers/refurbished, status endpoint secret-leakage checks |

---

### Frontend Production Build Verification

```powershell
cd "c:\Users\darsh\OneDrive\Desktop\SMART SHOP PROJECT\frontend"
npm run build
```

**Latest Observed Result**: Exited cleanly (`code 0`, `✓ 2205 modules transformed`, `✓ built in 11.14s`) producing chunked production assets (`react-vendor`, `charts-vendor`, `icons-vendor`, CSS & app bundles).

---

## 2. Offline vs Live Verification Boundaries

| Component | Verification Status | Notes |
| :--- | :--- | :--- |
| FastAPI Routes, Services & Schemas | **Verified via SQLite `:memory:` (`pytest`)** | Uses `tests/conftest.py` isolated DB session & `StaticPool` |
| Alembic Migrations (`0001`–`0004`) | **Verified offline PostgreSQL SQL DDL** | `alembic upgrade head --sql` compiles cleanly; live execution awaits `backend/.env` |
| Local PostgreSQL 18 Server | **Awaiting `backend/.env` credentials** | `check_database_connection()` reports `OperationalError` because local password/`.env` is unconfigured |
| Groq & Google Gemini AI | **Tested with mocked SDK clients** | Real network calls require `GROQ_API_KEY` and/or `GEMINI_API_KEY` |
| SerpApi / RapidAPI Product Search | **Tested with mocked HTTP transports/adapters** | Live scraping awaits `PRODUCT_PROVIDER` + `PRODUCT_DATA_API_KEY` |
| YouTube Data API & Captions | **Tested with mocked `httpx.MockTransport` & fetcher** | Live video/caption lookup awaits `YOUTUBE_API_KEY` |
| Background Scheduler | **Disabled by default (`false`)** | Tested synchronously via `run_once`; continuous polling requires `PRICE_SNAPSHOT_SCHEDULER_ENABLED=true` |

---

## 3. Manual End-to-End Verification Checklist (Once `backend/.env` Is Configured)

1. Run `alembic upgrade head && python -m database.seed_dev` inside `backend/`.
2. Start backend (`uvicorn main:app --reload --port 8000`) and frontend (`npm run dev`).
3. Visit `/about` and confirm **PostgreSQL Connected** + provider integration statuses.
4. Search `"Laptop"` on `/products`, open a detail page (`/products/:id`), inspect multi-store comparison, Smart Shopping Score, Price Intelligence trends, and trigger **Analyze Reviews** + **Record Snapshot**.
5. Save an item to Wishlist (`/wishlist`), set a target Price Alert below or near current price (`/price-tracker`), click **Evaluate Alerts Now**, and verify unread notification badge + `/notifications` page.
6. Verify `/assistant` persists guest/user chats across page reloads cleanly and `/offers` filters offers and refurbished items.
