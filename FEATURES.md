# SMART SHOP — Feature Specification Summary

---

## 1. Universal Shopping & Multi-Store Comparison
- Natural-language shopping query parser (`backend/services/search_nlp.py`) extracting categories, brands, min/max budgets, and rating floors from freeform prompts (e.g., *"Smartphones under 50000"*).
- Multi-category filtering across 14 product categories (`Smartphones`, `Laptops`, `Televisions`, `Refrigerators`, `Washing machines`, `Headphones`, `Fashion products`, `Books`, `Beauty products`, `Furniture`, `Grocery products`, `Sports products`, `Automotive products`, `Other products`).
- Side-by-side comparison (`/compare`) for up to 4 products highlighting lowest-price and highest-rated winners.
- Modular provider registry supporting `database` catalog mode out of the box plus `serpapi` and `rapidapi` adapters with non-secret health inspection and failure fallbacks.

## 2. Dual-Provider AI Features & Full-Page Chatbot
- **Groq Primary + Google Gemini Fallback** (`AIManager` in `backend/services/ai/ai_manager.py`): Routes inference to `openai/gpt-oss-120b` via Groq and automatically fails over to `gemini-3.8-flash` (`google-genai` Interactions API) on exceptions or outages.
- **Full-Page AI Shopping Assistant (`/assistant`)**: Grounded multi-turn conversation threads persisted in PostgreSQL, suggested shopping prompts, follow-up comparison awareness (`"similar"`, `"alternatives"`), conversation deletion, and strict guest cookie / authenticated user isolation.
- **Product & Comparison Explainers**: Structured JSON summaries, strengths, trade-offs, and ideal buyer fit on product detail pages.

## 3. Price Intelligence, Buy Advisor & Smart Shopping Score
- **Price Intelligence**: Historical low (with date & store), max, mean, `% vs average`, population volatility %, 5 deterministic trend bands (`Strongly Decreasing` to `Strongly Increasing`, or `Insufficient Data` when `< 2` points), and 7/30/90/180-day window deltas.
- **Buy Now or Wait Advisor**: Deterministic `BUY NOW`, `GOOD DEAL`, `WAIT`, or `INSUFFICIENT DATA` timing advice with factual reasons, uncertainty risks, confidence level (`High` / `Medium` / `Low`), and seed provenance disclosure.
- **Smart Shopping Score (0–100)**: Transparent 5-component scoring breakdown — Price Competitiveness (`35`), Product Rating (`20`), Review Quality (`15`), Historical Price Position (`20`), and Availability & Data Reliability (`10`) — awarding `0` cleanly when source signals are missing.
- **Deduplicated Price Snapshot Engine**: Suppresses duplicate unchanged price logs within `PRICE_SNAPSHOT_MIN_INTERVAL_MINUTES` and preserves stored history on external API failures.

## 4. Review Intelligence & YouTube Review Integration
- **Review Sentiment & Aspect Analysis**: Classifies individual reviews (`Positive`, `Negative`, `Neutral`, `Mixed`, `Unknown`) primarily from review text rather than blindly copying star ratings; extracts appreciation themes, complaints, and durability/performance/battery/build/value/reliability feedback.
- **Prompt Injection Defense & Caching**: Isolates untrusted review/transcript text in `<untrusted_review_data>` / `<untrusted_transcript_data>` tags, validates AI JSON via Pydantic schemas, deduplicates reviews via SHA-256 `content_hash`, and caches unchanged results keyed by `REVIEW_ANALYSIS_VERSION`.
- **YouTube Data API v3 Integration**: Queries review videos using brand/title/category hints, caches statistics and metadata for `YOUTUBE_CACHE_HOURS`, skips deleted/private entries, handles quota limits safely, and separates creator commentary from verified-purchase store reviews.
- **Honest Transcript Analysis**: Summarizes captions/transcript text only when authorized text is genuinely obtained; never fabricates summaries from video titles when captions are disabled or unavailable.

## 5. Persistent Wishlist, Price Alerts, Notifications, Offers & Refurbished Hub
- **Wishlist (`/wishlist`)**: PostgreSQL-backed wishlist for users & signed guest sessions enriched with current lowest price, historical min/avg, price trend, Smart Shopping Score, compare buttons, and 1-click price tracking.
- **Price Alerts (`/price-tracker`)**: Track lowest overall price or specific store offers by target price or `%` drop; edit targets, pause/resume, inspect evaluation timestamps & trigger history, and guard against out-of-stock/duplicate false alerts.
- **Notifications (`/notifications`)**: Paginated, category-filterable, deduplicated notifications across `Price Drop`, `Price Target Reached`, `Wishlist Update`, `Offer Available`, `Product Availability Update`, and `System Notification`.
- **Smart Offers Hub & Refurbished Discovery (`/offers`)**: 10 offer categories, retailer/event filters, discount/expiry sorting, expired & unverified coupon transparency, external URL scheme sanitization, and refurbished filtering (`Like New`, `Excellent`, `Good`, `Fair`, `Used`) with explicit missing-warranty/return-policy warnings.
- **Opt-In Background Scheduler**: Disabled by default (`PRICE_SNAPSHOT_SCHEDULER_ENABLED=false`), supporting lock-protected snapshot, alert evaluation, and offer refresh passes when enabled.
