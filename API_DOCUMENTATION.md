# SMART SHOP — REST API Documentation

- **Base URL**: `http://localhost:8000/api/v1` (plus root summary at `GET /`)
- **Interactive Docs**: `http://localhost:8000/docs` (Swagger UI) & `http://localhost:8000/redoc`
- **Authentication**:
  - **User Auth**: `Authorization: Bearer <access_token>` (HS256 JWT with `typ="access"`).
  - **Anonymous Guest Ownership**: Signed `HttpOnly`, `SameSite=Lax` cookie `smart_shop_guest_session` (`typ="guest"`, issued automatically by backend; request-body user/guest IDs are ignored).
- **Rate Limiting**: Mutating/AI/external endpoints enforce sliding-window IP rate limits (`RATE_LIMIT_REQUESTS_PER_MINUTE`, returning `429 Too Many Requests`).
- **Standard Error Payload**: `{ "detail": "<safe human-readable message>" }` (`401` Unauthorized, `403` Forbidden, `404` Not Found, `409` Conflict, `422` Unprocessable Content, `503` Database Unavailable).

---

## 1. System Health & Scheduler

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Public | Root metadata (`name`, `version`, `docs`, `health`). |
| `GET` | `/api/v1/health` | Public | Safe PostgreSQL connection status and boolean integration flags (never exposes API keys). |
| `GET` | `/api/v1/scheduler/status` | Public | Reports whether `PRICE_SNAPSHOT_SCHEDULER_ENABLED` background monitoring is running or disabled, plus last cycle status. |

---

## 2. Authentication & Profile

| Method | Endpoint | Auth | Request Body | Response |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | Public | `{email, full_name, password (>=8 chars), preferred_currency?, budget_preference?}` | `201`: `{access_token, token_type, user}`. (`409` on duplicate email) |
| `POST` | `/api/v1/auth/login` | Public | `{email, password}` | `200`: `{access_token, token_type, user}`. (`401` on invalid credentials) |
| `GET` | `/api/v1/auth/me` | Bearer | — | `200`: `UserResponse` |
| `PUT` | `/api/v1/auth/me` | Bearer | `{full_name?, preferred_currency?, budget_preference?}` | `200`: Updated `UserResponse` |

---

## 3. Universal Search, Product Catalog & Store Comparison

| Method | Endpoint | Auth | Parameters | Response |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/products` | Public | `q`, `category`, `brand`, `min_price`, `max_price`, `min_rating (0..5)`, `sort_by (relevance\|price_asc\|price_desc\|rating_desc)`, `page`, `page_size (1..50)` | `ProductSearchResponse` with `items`, `total`, `provider_used`, `provider_status`, `parsed_query` |
| `GET` | `/api/v1/products/providers` | Public | — | Active `PRODUCT_PROVIDER` & external adapter readiness |
| `GET` | `/api/v1/products/categories` | Public | — | `List[str]` of catalog categories |
| `GET` | `/api/v1/products/brands` | Public | `category?` | `List[str]` of brands |
| `GET` | `/api/v1/products/compare` | Public | `ids` (comma-separated, e.g. `1,2,3`, max 4) | `MultiProductCompareResponse` (`products`, `spec_keys`, `best_price_product_id`, `best_rating_product_id`) |
| `GET` | `/api/v1/products/{product_id}` | Public | — | `ProductDetailResponse` (lowest-to-highest `prices` + `price_history`) |
| `GET` | `/api/v1/products/{product_id}/prices` | Public | `refresh (bool=false)` | `StoreComparisonResponse` |
| `GET` | `/api/v1/stores` | Public | — | `List[StoreResponse]` |

---

## 4. AI Providers, Shopping Chatbot & Recommendations

| Method | Endpoint | Auth / Rate Limit | Payload / Query | Response |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/ai/status` | Public | — | Groq (`openai/gpt-oss-120b`) & Gemini (`gemini-3.8-flash`) configuration status (no secrets) |
| `POST` | `/api/v1/ai/verify` | Rate-limited | `{provider?, run_live_ping?}` | `AIVerifyResponse` (`connected` / `configured` / `awaiting_api_configuration`) |
| `POST` | `/api/v1/ai/explain-product` | Rate-limited | `{product_id, question?, preferred_provider?}` | Grounded summary, `advantages`, `disadvantages`, `best_for`, `ai_status` |
| `POST` | `/api/v1/ai/compare-summary` | Rate-limited | `{product_ids (2..4), preferred_provider?}` | `value_winner`, `performance_winner`, `buyer_recommendations` |
| `POST` | `/api/v1/ai/chat` | Optional Bearer or Signed Guest Cookie, Rate-limited | `{message (1..2000), conversation_id?, preferred_provider?}` | `ChatReplyResponse` with persistent message IDs, factual product cards & comparison notes |
| `GET` | `/api/v1/ai/conversations` | Bearer or Signed Guest Cookie | — | Strictly owner-scoped `List[ChatSessionSummary]` |
| `GET` | `/api/v1/ai/conversations/{conversation_id}` | Owner-enforced (`403`/`401`) | — | Ordered conversation messages & product cards |
| `DELETE` | `/api/v1/ai/conversations/{conversation_id}` | Owner-enforced (`403`/`401`) | — | `200`: `{"message": "Conversation deleted."}` |
| `POST` | `/api/v1/ai/recommendations` | Rate-limited | `{budget?, category?, brand?, query?, feature_focus?, preferred_provider?, limit?}` | Ranked `RecommendationResponse` |
| `GET` | `/api/v1/ai/recommendations/product/{product_id}` | Public | `limit (1..8)` | Similar category items & alternative brand picks |

---

## 5. Price Intelligence, Snapshots, Buy Advice & Smart Shopping Score

| Method | Endpoint | Auth / Rate Limit | Parameters / Body | Response |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/products/{product_id}/price-intelligence` | Public | `include_ai (bool=false)` | Historical min/max/avg, `% vs average`, `volatility_percent`, `trend_label`, 7/30/90/180d `window_changes`, `store_comparison`, `insufficient_history_notice` |
| `GET` | `/api/v1/products/{product_id}/price-history` | Public | — | Chronological history with `verified_live_points` vs `reference_seed_points` counts |
| `GET` | `/api/v1/products/{product_id}/smart-score` | Public | — | Deterministic 0–100 `SmartScoreResponse`, 5 components (`35+20+15+20+10`), `grade`, `confidence`, `data_coverage_percent` |
| `GET` | `/api/v1/products/{product_id}/buy-advice` | Public | `include_ai (bool=false)` | `BUY NOW`, `GOOD DEAL`, `WAIT`, or `INSUFFICIENT DATA`, with reasons & risks |
| `POST` | `/api/v1/prices/snapshot` | Rate-limited | `{product_id?, query?, force?}` | Deduplicated snapshot capture summary; triggers matching active alert evaluations |

---

## 6. Review Intelligence & YouTube Reviews

| Method | Endpoint | Auth / Rate Limit | Parameters / Body | Response |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/products/{product_id}/review-intelligence` | Public | — | Deterministic sentiment counts/percentages, overall sentiment, cached or text-derived themes, `aspect_feedback`, `important_limitations` |
| `GET` | `/api/v1/products/{product_id}/reviews` | Public | `sentiment (Positive\|Negative\|Neutral\|Mixed\|Unknown\|all)`, `sort_by (date_desc\|date_asc\|rating_desc\|rating_asc)`, `page`, `page_size (1..50)` | Paginated `ReviewListResponse` + `sentiment_counts` |
| `POST` | `/api/v1/products/{product_id}/analyze-reviews` | Rate-limited | `{force?, preferred_provider?}` | Classifies stale/pending reviews & caches qualitative AI/text themes (`ReviewIntelligenceResponse`) |
| `GET` | `/api/v1/reviews/{review_id}/analysis` | Public | `force (bool=false)` | Individual text-first `ReviewSingleAnalysisResponse` |
| `GET` | `/api/v1/products/{product_id}/videos` | Public | `refresh (bool=false)`, `page`, `page_size (1..20)`, `page_token?` | Cached or YouTube Data API review videos (`ProductVideosResponse`) |
| `POST` | `/api/v1/products/{product_id}/videos/refresh` | Rate-limited | `{page_token?, max_results?, force?}` | Refreshes metadata from YouTube API preserving cache on errors/quota hits |
| `POST` | `/api/v1/videos/{video_id}/analyze-transcript` | Rate-limited | `{transcript_text?, preferred_provider?}` | Summarizes authorized transcript text only; returns `transcript_unavailable` honestly if unavailable |

---

## 7. Persistent Wishlist, Price Alerts, Notifications, Offers & Refurbished

### Wishlist
- `GET /api/v1/wishlist` — Enriched owner wishlist (`WishlistListResponse` with Smart Score & trend).
- `POST /api/v1/wishlist` — Body: `{product_id, notes?}` (`201`, or `409` on duplicate).
- `DELETE /api/v1/wishlist/{wishlist_id}` — Owner-enforced delete (`403`/`401` on unauthorized access).

### Price Alerts
- `GET /api/v1/price-alerts` — List user/guest alerts.
- `POST /api/v1/price-alerts` (rate-limited) — Body: `{product_id, target_price (>0), store_id?, target_drop_percent?, currency?}` (`201`, or `409` duplicate active target).
- `POST /api/v1/price-alerts/evaluate` (rate-limited) — Query: `product_id?`; evaluates owner's active alerts and emits deduplicated notifications.
- `PATCH /api/v1/price-alerts/{alert_id}` — Body: `{target_price?, store_id?, clear_store?, target_drop_percent?, is_active?}`.
- `DELETE /api/v1/price-alerts/{alert_id}` — Owner-enforced delete.

### Notifications
- `GET /api/v1/notifications` — Query: `notification_type?`, `unread_only (bool)`, `page`, `page_size` -> paginated `NotificationListResponse`.
- `GET /api/v1/notifications/unread-count` -> `{unread_count}`.
- `PATCH /api/v1/notifications/{notification_id}/read` -> marks read (`403`/`401` across owners).
- `POST /api/v1/notifications/mark-all-read` -> marks all unread items for owner as read.
- `DELETE /api/v1/notifications/{notification_id}` -> owner-enforced deletion.

### Smart Offers Hub & Refurbished Discovery
- `GET /api/v1/offers` — Query: `event_name?`, `category?`, `retailer?`, `sort_by (discount_desc|expiring_soon|newest)`, `include_expired (bool=true)` -> `List[OfferResponse]`.
- `GET /api/v1/offers/categories` -> `List[OfferCategorySummary]` across 10 canonical categories.
- `POST /api/v1/offers/refresh` (rate-limited) -> Query: `query?` -> refreshes deals safely from external provider.
- `GET /api/v1/offers/{offer_id}` -> `OfferResponse` (`404` if missing).
- `GET /api/v1/refurbished` — Query: `product_id?`, `q?`, `condition?`, `category?`, `min_price?`, `max_price?`, `sort_by (price_asc|savings_desc)` -> `List[RefurbishedProductResponse]`.
- `GET /api/v1/refurbished/{refurbished_id}` -> `RefurbishedProductResponse` (`404` if missing).
