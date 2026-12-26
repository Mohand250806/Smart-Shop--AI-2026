# SMART SHOP — Database Architecture Documentation

SMART SHOP uses **14 normalized PostgreSQL tables** defined via SQLAlchemy 2.0 ORM (`backend/models/`) and versioned through **Alembic** (`backend/alembic/versions/`). `JSONB` is used on PostgreSQL (`JSON().with_variant(JSONB(), "postgresql")`) and falls back transparently to `JSON` for isolated SQLite `:memory:` unit testing.

---

## 1. Entity Overview (14 Tables)

| Table | Model File | Purpose |
| :--- | :--- | :--- |
| `users` | `models/user.py` | User accounts, bcrypt password hashes, currency & budget preferences |
| `stores` | `models/store.py` | Verified online retailers (`name`, `slug`, `domain`, `trust_score`) |
| `products` | `models/product.py` | Core product catalog, `JSONB` specs, rating summary & cached review analysis fields |
| `product_prices` | `models/product.py` | Current store-specific price, MRP/original price, discount %, stock & URL |
| `price_history` | `models/product.py` | Timestamped price snapshots with `source_provider` & `is_reference_seed` |
| `wishlists` | `models/user.py` | Saved product shortlists owned by authenticated `user_id` or `guest_session_id` |
| `price_alerts` | `models/user.py` | Target price & % drop monitors scoped optionally per `store_id` & owner |
| `notifications` | `models/user.py` | Deduplicated alerts (`dedup_key`), read status & timestamps scoped to owner |
| `reviews` | `models/product.py` | Deduplicated product reviews (`content_hash`), optional verified-purchase status & sentiment cache |
| `review_videos` | `models/product.py` | Cached YouTube video metadata, statistics & optional transcript analysis JSON |
| `offers` | `models/product.py` | Seasonal/retailer deals, start/expiry dates, coupon verification flag & `offer_hash` |
| `refurbished_products` | `models/product.py` | Refurbished/open-box/used listings with nullable `warranty_info` & `return_policy` |
| `chat_sessions` | `models/chat.py` | AI Assistant sessions owned strictly by `user_id` or signed `guest_session_id` |
| `chat_messages` | `models/chat.py` | Chronological chat turns, `recommended_product_ids_json` & provider metadata |

---

## 2. Key Relationships & Foreign Keys

- **User-Owned Collections (`CASCADE` delete)**:
  - `users.id` -> `wishlists.user_id` (nullable for guests), `price_alerts.user_id` (nullable), `notifications.user_id` (nullable), `chat_sessions.user_id` (nullable).
  - `chat_sessions.id` -> `chat_messages.session_id` (`CASCADE`).
- **Product Ecosystem**:
  - `products.id` -> `product_prices.product_id`, `price_history.product_id`, `reviews.product_id`, `review_videos.product_id`, `wishlists.product_id`, `price_alerts.product_id`, `refurbished_products.product_id` (`CASCADE`).
  - `products.id` -> `offers.product_id`, `notifications.product_id` (`SET NULL`).
- **Store & Optional Review Associations**:
  - `stores.id` -> `product_prices.store_id` & `price_history.store_id` (`CASCADE`); optional `SET NULL` links from `reviews.store_id`, `offers.store_id`, `refurbished_products.store_id`, `price_alerts.store_id`.
  - Optional links from `reviews.user_id` (`users.id`, `SET NULL`), `reviews.product_price_id` (`product_prices.id`, `SET NULL`), and `notifications.price_alert_id` (`price_alerts.id`, `SET NULL`).

---

## 3. Critical Constraints & Indexes

- **Unique Constraints (Duplicate Prevention)**:
  - `users.email`, `stores.name`, `stores.slug`, `products.slug`
  - `uq_product_store_price` (`product_prices`: `(product_id, store_id)`)
  - `uq_wishlist_user_product` (`wishlists`: `(user_id, product_id)`)
  - `uq_wishlist_guest_product` (`wishlists`: `(guest_session_id, product_id)`)
  - `uq_reviews_product_content_hash` (`reviews`: `(product_id, content_hash)`)
  - `uq_product_youtube_video` (`review_videos`: `(product_id, youtube_video_id)`)
  - `uq_offers_offer_hash` (`offers`: `offer_hash`)
- **Check Constraints (Data Integrity)**:
  - `ck_users_budget_non_neg` (`budget_preference IS NULL OR >= 0`)
  - `ck_products_rating_range` & `ck_reviews_rating_range` (`IS NULL OR 0..5`)
  - `ck_product_prices_current_non_neg`, `ck_price_history_non_neg`, `ck_refurbished_price_positive` (`> 0`)
  - `ck_reviews_sentiment_range` (`0..1`)
  - `ck_price_alert_target_positive` (`target_price > 0`) & `ck_price_alert_drop_pct_range` (`0 < x < 100`)
- **Composite Indexes**:
  - `ix_products_cat_brand`, `ix_products_source_ext`, `ix_product_prices_product_current`, `ix_price_history_prod_time`, `ix_reviews_product_sentiment`, `ix_chat_sessions_user_updated`, `ix_chat_sessions_guest_updated`, `ix_offers_category_discount`, `ix_notifications_user_read`, `ix_notifications_guest_read`.

---

## 4. Alembic Migration History (`backend/alembic/versions/`)

1. **`0001_initial_schema`** (`0001_initial_schema.py`): Creates all 14 domain tables, constraints, and base indexes.
2. **`0002_guest_chat_price_src`** (`0002_guest_chat_and_price_history_source.py`): Adds `chat_sessions.guest_session_id` + indexes and `price_history.source_provider` / `is_reference_seed`.
3. **`0003_review_intel_yt`** (`0003_review_intelligence_and_youtube.py`): Adds product review-analysis cache columns, `reviews` deduplication/provenance/analysis columns, nullable `author_name`/`rating`, and `review_videos` metadata/cache/transcript JSON columns.
4. **`0004_phase9_hub`** (`0004_phase9_shopping_hub.py`, `head`): Adds guest ownership columns on `wishlists`, `price_alerts`, `notifications`; alert store/percentage/tracking columns; notification `dedup_key`; offer `offer_hash`/`discount_percent`/`coupon_verified`/`last_verified_at`; and nullable `refurbished_products.warranty_info` + `return_policy`/`seller_name`.

Verify offline PostgreSQL SQL compilation at any time without a live DB connection:

```powershell
cd backend
.\.venv\Scripts\alembic.exe upgrade head --sql
```
