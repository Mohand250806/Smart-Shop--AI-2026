"""Review ingestion deduplication, category-aware aspect analysis, sentiment classification,
and sentence-based AI Review Intelligence service."""

from datetime import datetime, timezone
import hashlib
import math
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import case, desc, func, or_, select
from sqlalchemy.orm import Session, joinedload

from config.settings import Settings, get_settings
from models.product import Product, Review
from schemas.review import (
    AIProductInsightsResponse,
    AIReviewOverallSummary,
    AspectFeedbackSummary,
    DynamicAspectAnalysis,
    ReviewIntelligenceResponse,
    ReviewItemResponse,
    ReviewListResponse,
    ReviewSingleAnalysisResponse,
    StoreOption,
    StoreReviewComparisonItem,
)
from services.ai.ai_manager import AIManager, get_ai_manager
from services.ai.base import AIMessage, AIRequest
from services.ai.prompts import (
    AI_PRODUCT_REVIEW_INSIGHTS_SCHEMA,
    UNTRUSTED_REVIEW_SYSTEM_PROMPT,
    build_ai_product_review_insights_prompt,
    build_review_sentiment_prompt,
    build_review_themes_prompt,
)
from services.ai.response_parser import parse_structured_model
from services.review_aspects import (
    AspectDefinition,
    detect_dynamic_aspects_from_texts,
    detect_review_category,
    find_mentioned_aspects,
    get_aspects_for_category,
    keyword_matches_text,
)

CANONICAL_LABELS = ("Positive", "Negative", "Neutral", "Mixed", "Unknown")
REVIEW_INTEL_FORMAT_VERSION = "ri-v2"
MIN_RECOMMENDED_REVIEWS = 3

POSITIVE_WORDS = {
    "good",
    "great",
    "excellent",
    "superb",
    "amazing",
    "awesome",
    "smooth",
    "smoothly",
    "fast",
    "crisp",
    "bright",
    "vibrant",
    "solid",
    "reliable",
    "durable",
    "love",
    "loved",
    "best",
    "impressive",
    "worth",
    "value",
    "clean",
    "sharp",
    "comfortable",
    "soft",
    "breathable",
    "quiet",
    "silent",
    "efficient",
    "top",
    "responsive",
    "spacious",
    "fresh",
    "punchy",
    "balanced",
    "sturdy",
    "accurate",
    "natural",
    "premium",
    "lightweight",
    "spotless",
    "clear",
    "helpful",
    "engaging",
}

NEGATIVE_WORDS = {
    "bad",
    "poor",
    "terrible",
    "awful",
    "worst",
    "slow",
    "lag",
    "lags",
    "laggy",
    "stutter",
    "heat",
    "heats",
    "heating",
    "hot",
    "overheat",
    "overheating",
    "throttling",
    "bulky",
    "heavy",
    "average",
    "mediocre",
    "expensive",
    "overpriced",
    "noisy",
    "loud",
    "vibration",
    "vibrates",
    "fragile",
    "flimsy",
    "defective",
    "defect",
    "broken",
    "drain",
    "drains",
    "disappointed",
    "issue",
    "issues",
    "problem",
    "problems",
    "weak",
    "bug",
    "bugs",
    "buggy",
    "crash",
    "bloat",
    "tight",
    "loose",
    "fade",
    "faded",
    "shrink",
    "shrunk",
    "slippery",
    "muffled",
    "distort",
    "distortion",
    "dated",
    "missing",
    "complaint",
    "rough",
    "itchy",
    "uncomfortable",
    "pain",
    "peeling",
    "damaged",
    "dim",
    "muddy",
}

NEGATIONS = {"no", "not", "never", "without", "zero", "hardly", "barely", "doesn't", "doesnt", "didn't", "didnt", "isn't", "isnt", "wasn't", "wasnt"}

ASPECT_KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "durability": ("durable", "durability", "scratch", "wear", "tear", "longevity", "lasts", "hinge", "months", "shrink"),
    "performance": ("fast", "speed", "smooth", "performance", "processor", "gpu", "cuda", "gaming", "lag", "throttling", "latency", "anc", "cooling", "washing", "cleaning"),
    "battery": ("battery", "charge", "charging", "backup", "mah", "hours", "drain", "charger", "standby", "watt"),
    "build_quality": ("build", "metallic", "plastic", "aluminum", "weight", "bulky", "heavy", "sturdy", "finish", "design", "ergonomic", "fabric", "stitching", "sole", "material"),
    "value_for_money": ("price", "value", "worth", "budget", "deal", "expensive", "overpriced", "cost", "money", "affordable"),
    "reliability": ("reliable", "reliability", "issue", "defect", "bug", "crash", "warranty", "consistent", "disconnect", "thermal", "overheat", "overheating"),
}


class _AISentimentItem(BaseModel):
    id: int
    sentiment_label: str
    sentiment_score: float = Field(ge=0.0, le=1.0)
    positives: List[str] = []
    negatives: List[str] = []
    aspects: Dict[str, str] = {}
    reasoning: str = ""


class _AISentimentBatch(BaseModel):
    reviews: List[_AISentimentItem] = []


class _AIAspectItem(BaseModel):
    name: str
    sentiment: str = "Not Mentioned"
    explanation: str = ""


class _AIThemesPayload(BaseModel):
    overall_opinion: str = ""
    positive_feedback: List[str] = []
    negative_feedback: List[str] = []
    main_positive_themes: List[str] = []
    main_negative_themes: List[str] = []
    common_complaints: List[str] = []
    frequently_appreciated_features: List[str] = []
    aspect_analyses: List[_AIAspectItem] = []
    value_for_money_perception: str = ""
    customer_satisfaction_summary: str = ""
    final_verdict: str = ""
    durability: str = "Not mentioned in available reviews."
    performance: str = "Not mentioned in available reviews."
    battery: str = "Not mentioned in available reviews."
    build_quality: str = "Not mentioned in available reviews."
    value_for_money: str = "Not mentioned in available reviews."
    reliability: str = "Not mentioned in available reviews."
    recurring_issues: List[str] = []


class _AIProductInsightsOverallPayload(BaseModel):
    overview: str = ""
    strengths: str = ""
    weaknesses: str = ""
    performance: str = ""
    build_quality: str = ""
    value_for_money: str = ""


class _AIProductInsightsPayload(BaseModel):
    overall_opinion: str = ""
    positive_insights: List[str] = []
    negative_insights: List[str] = []
    neutral_insights: List[str] = []
    aspect_analyses: List[_AIAspectItem] = []
    overall_summary: _AIProductInsightsOverallPayload = _AIProductInsightsOverallPayload()
    final_verdict: str = ""


AI_INSIGHTS_VERSION = "ai-insights-v2"
_ACCEPTED_AI_INSIGHT_VERSIONS = ("ai-insights-v2", "ai-insights-v1")
AI_INSIGHTS_SYSTEM_PROMPT = (
    "You are an objective, honest product analyst for SMARTSHOP AI. "
    "Generate natural, sentence-based, category-aware AI-Generated Product Insights tailored to the exact model provided. "
    "Write complete, grammatically correct sentences (never keyword lists or single-word labels). "
    "Never pretend these insights are genuine buyer reviews, never use first-person buyer claims, and never fabricate "
    "customer counts, star ratings, prices, discounts, or unverified specs."
)


def _normalize_aspect_sentiment(raw: Optional[str]) -> str:
    if not raw:
        return "Not Mentioned"
    low = raw.strip().lower()
    mapping = {
        "positive": "Positive",
        "negative": "Negative",
        "mixed": "Mixed",
        "neutral": "Neutral",
        "not mentioned": "Not Mentioned",
        "not_mentioned": "Not Mentioned",
        "unknown": "Not Mentioned",
    }
    return mapping.get(low, "Neutral")


def _slug_aspect_key(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", (name or "").strip().lower()).strip("_") or "aspect"


def _star_bucket(rating: Optional[float]) -> Optional[int]:
    """Map a numeric rating in [0, 5] into an integer star bucket 1..5 using half-up rounding."""
    if rating is None:
        return None
    try:
        val = float(rating)
    except (TypeError, ValueError):
        return None
    if math.isnan(val) or val <= 0:
        return None
    return int(min(5, max(1, math.floor(val + 0.5))))


def _compute_rating_stats(reviews: Sequence[Review]) -> Tuple[Optional[float], int, Dict[str, int]]:
    """Compute exact average rating and 5..1 star distribution strictly from stored review rows."""
    dist: Dict[str, int] = {"5": 0, "4": 0, "3": 0, "2": 0, "1": 0}
    ratings: List[float] = []
    for r in reviews:
        if r.rating is not None:
            val = float(r.rating)
            if not math.isnan(val) and 0.0 <= val <= 5.0:
                ratings.append(val)
                b = _star_bucket(val)
                if b is not None:
                    dist[str(b)] += 1
    avg = round(sum(ratings) / len(ratings), 2) if ratings else None
    return avg, len(ratings), dist


def _ensure_sentence(text: str) -> str:
    """Clean whitespace and ensure a prose sentence ends with terminal punctuation."""
    s = _sanitize_text_item(text, 480)
    if not s:
        return ""
    if s[-1] not in ".!?":
        s = f"{s}."
    return s


def _join_natural_list(items: Sequence[str]) -> str:
    cleaned = [str(x).strip() for x in items if str(x).strip()]
    if not cleaned:
        return ""
    if len(cleaned) == 1:
        return cleaned[0]
    if len(cleaned) == 2:
        return f"{cleaned[0]} and {cleaned[1]}"
    return f"{', '.join(cleaned[:-1])}, and {cleaned[-1]}"


def _sentence_polarity(sentence: str) -> str:
    """Classify polarity of a single sentence/clause for aspect-level evidence tracking."""
    tokens = re.findall(r"[a-zA-Z']+", (sentence or "").lower())
    pos = 0
    neg = 0
    for i, tok in enumerate(tokens):
        negated = (i > 0 and tokens[i - 1] in NEGATIONS) or (i > 1 and tokens[i - 2] in NEGATIONS)
        if tok in POSITIVE_WORDS:
            if negated:
                neg += 1
            else:
                pos += 1
        elif tok in NEGATIVE_WORDS:
            if negated:
                pos += 1
            else:
                neg += 1
    if pos > 0 and neg > 0:
        if min(pos, neg) / max(pos, neg) >= 0.5:
            return "Mixed"
        return "Positive" if pos > neg else "Negative"
    if pos > 0:
        return "Positive"
    if neg > 0:
        return "Negative"
    return "Neutral"


def _resolve_product_aspects(product: Product, reviews: Sequence[Review]) -> Tuple[str, List[AspectDefinition]]:
    """Detect the product's review category and assemble category + dynamically discovered aspects."""
    category = detect_review_category(
        product.title,
        raw_category=product.category,
        specs=product.specs_json if isinstance(product.specs_json, dict) else None,
    )
    base_aspects = get_aspects_for_category(category)
    texts = [f"{r.title or ''} {r.content or ''}" for r in reviews]
    if texts:
        dynamic = detect_dynamic_aspects_from_texts(
            texts,
            existing_keys=[a.key for a in base_aspects],
            max_aspects=3,
        )
        # Only add dynamically discovered aspects that aren't already labeled similarly
        existing_labels = {a.label.lower() for a in base_aspects}
        for d in dynamic:
            if d.label.lower() not in existing_labels:
                base_aspects.append(d)
                existing_labels.add(d.label.lower())
    return category, base_aspects


def _measure_aspect_mentions(
    reviews: Sequence[Review],
    aspect_defs: Sequence[AspectDefinition],
) -> Dict[str, Dict[str, Any]]:
    """Measurably count reviews mentioning each aspect and track clause-level sentiment."""
    stats: Dict[str, Dict[str, Any]] = {
        a.key: {
            "def": a,
            "mention_count": 0,
            "pos": 0,
            "neg": 0,
            "neu": 0,
            "mixed": 0,
            "snippets": [],
        }
        for a in aspect_defs
    }

    for rev in reviews:
        full_text = f"{rev.title or ''}. {rev.content or ''}".strip()
        if not full_text:
            continue
        clauses = [c.strip() for c in re.split(r"(?<=[.!?])\s+|\s*[;\n]\s*", full_text) if len(c.strip()) >= 8]
        matched_in_review = set()

        for adef in aspect_defs:
            aspect_clauses = [c for c in clauses if any(keyword_matches_text(kw, c.lower()) for kw in adef.keywords)]
            if not aspect_clauses:
                continue
            matched_in_review.add(adef.key)
            bucket = stats[adef.key]
            bucket["mention_count"] += 1

            # Determine sentiment for this aspect inside this review
            clause_pols = [_sentence_polarity(c) for c in aspect_clauses]
            has_pos = "Positive" in clause_pols
            has_neg = "Negative" in clause_pols
            has_mix = "Mixed" in clause_pols

            if has_mix or (has_pos and has_neg):
                bucket["mixed"] += 1
            elif has_pos:
                bucket["pos"] += 1
            elif has_neg:
                bucket["neg"] += 1
            else:
                # Fall back carefully to review-level sentiment only when clause itself is neutral
                rev_lbl = normalize_sentiment_label(rev.sentiment_label)
                if rev_lbl == "Positive":
                    bucket["pos"] += 1
                elif rev_lbl == "Negative":
                    bucket["neg"] += 1
                elif rev_lbl == "Mixed":
                    bucket["mixed"] += 1
                else:
                    bucket["neu"] += 1

            # Keep clean concise clause for grounded reference
            for cl in aspect_clauses[:1]:
                cleaned = _sanitize_text_item(cl, 200)
                if cleaned and cleaned not in bucket["snippets"]:
                    bucket["snippets"].append(cleaned)

    return stats


def _aspect_sentiment_from_counts(pos: int, neg: int, neu: int, mixed: int, total: int) -> str:
    if total == 0:
        return "Not Mentioned"
    if mixed > 0 or (pos > 0 and neg > 0):
        # Strongly skewed positive/negative still reads honestly
        if pos >= (neg + mixed) * 2 and pos >= 2:
            return "Positive"
        if neg >= (pos + mixed) * 2 and neg >= 2:
            return "Negative"
        return "Mixed"
    if pos > neg and pos > neu:
        return "Positive"
    if neg > pos and neg > neu:
        return "Negative"
    if pos > 0 and neg == 0:
        return "Positive"
    if neg > 0 and pos == 0:
        return "Negative"
    return "Neutral"


def _build_deterministic_aspect_analyses(
    product_title: str,
    reviews: Sequence[Review],
    aspect_defs: Sequence[AspectDefinition],
) -> List[DynamicAspectAnalysis]:
    """Generate complete, natural-sentence aspect analyses strictly from measured review mentions."""
    measured = _measure_aspect_mentions(reviews, aspect_defs)
    results: List[DynamicAspectAnalysis] = []

    for adef in aspect_defs:
        entry = measured[adef.key]
        cnt = entry["mention_count"]
        pos = entry["pos"]
        neg = entry["neg"]
        neu = entry["neu"]
        mixed = entry["mixed"]

        if cnt == 0:
            results.append(
                DynamicAspectAnalysis(
                    key=adef.key,
                    name=adef.label,
                    sentiment="Not Mentioned",
                    mention_count=0,
                    positive_mentions=0,
                    negative_mentions=0,
                    neutral_mentions=0,
                    explanation=f"Available customer reviews do not provide feedback on {adef.topic_phrase} yet.",
                    evidence_available=False,
                )
            )
            continue

        sent = _aspect_sentiment_from_counts(pos, neg, neu, mixed, cnt)
        rev_word = "review" if cnt == 1 else "reviews"

        if sent == "Positive":
            explanation = (
                f"Customers generally speak positively about {adef.topic_phrase} across {cnt} {rev_word}."
            )
        elif sent == "Negative":
            explanation = (
                f"Customers raise concerns about {adef.topic_phrase} across {cnt} {rev_word}."
            )
        elif sent == "Mixed":
            explanation = (
                f"Customer opinions on {adef.topic_phrase} are mixed across {cnt} {rev_word}, "
                f"with {pos} positive and {neg} negative mention(s)."
            )
        else:
            explanation = (
                f"Customers mention {adef.topic_phrase} neutrally across {cnt} {rev_word} without strong praise or complaints."
            )

        # Append one crisp grounded detail if available and distinct
        if entry["snippets"]:
            excerpt = _ensure_sentence(entry["snippets"][0]).rstrip(".")
            if len(excerpt) <= 140:
                explanation = f"{explanation} One reviewer noted: \"{excerpt}.\""

        results.append(
            DynamicAspectAnalysis(
                key=adef.key,
                name=adef.label,
                sentiment=sent,
                mention_count=cnt,
                positive_mentions=pos,
                negative_mentions=neg,
                neutral_mentions=neu,
                explanation=explanation,
                evidence_available=True,
            )
        )

    return results


def _merge_ai_and_measured_aspects(
    product_title: str,
    reviews: Sequence[Review],
    aspect_defs: Sequence[AspectDefinition],
    ai_aspects: Sequence[_AIAspectItem],
) -> List[DynamicAspectAnalysis]:
    """Combine AI natural-language explanations with deterministic, measurable mention counts."""
    det_list = _build_deterministic_aspect_analyses(product_title, reviews, aspect_defs)
    det_by_key = {d.key: d for d in det_list}
    det_by_name = {d.name.lower(): d for d in det_list}

    ai_map: Dict[str, _AIAspectItem] = {}
    for item in ai_aspects or []:
        n = _sanitize_text_item(item.name, 80)
        if n:
            ai_map[n.lower()] = item

    merged: List[DynamicAspectAnalysis] = []
    seen_keys = set()

    for det in det_list:
        seen_keys.add(det.key)
        ai_match = ai_map.get(det.name.lower())
        if ai_match is None:
            # Soft match ignoring punctuation/spaces
            slug = _slug_aspect_key(det.name)
            for k, v in ai_map.items():
                if _slug_aspect_key(k) == slug:
                    ai_match = v
                    break

        if ai_match is not None and _sanitize_text_item(ai_match.explanation, 420):
            ai_sent = _normalize_aspect_sentiment(ai_match.sentiment)
            # If deterministic scanner found zero keyword hits, keep AI explanation only if grounded
            final_sent = det.sentiment if det.evidence_available and ai_sent == "Not Mentioned" else ai_sent
            merged.append(
                DynamicAspectAnalysis(
                    key=det.key,
                    name=det.name,
                    sentiment=final_sent,
                    mention_count=det.mention_count,
                    positive_mentions=det.positive_mentions,
                    negative_mentions=det.negative_mentions,
                    neutral_mentions=det.neutral_mentions,
                    explanation=_ensure_sentence(ai_match.explanation),
                    evidence_available=det.evidence_available or (final_sent != "Not Mentioned"),
                )
            )
        else:
            merged.append(det)

    # Keep any extra dynamically detected aspects returned by AI
    for item in ai_aspects or []:
        clean_name = _sanitize_text_item(item.name, 80)
        slug = _slug_aspect_key(clean_name)
        if not clean_name or slug in seen_keys or clean_name.lower() in det_by_name:
            continue
        expl = _ensure_sentence(item.explanation)
        if not expl:
            continue
        seen_keys.add(slug)
        sent = _normalize_aspect_sentiment(item.sentiment)
        merged.append(
            DynamicAspectAnalysis(
                key=slug,
                name=clean_name,
                sentiment=sent,
                mention_count=None,
                positive_mentions=0,
                negative_mentions=0,
                neutral_mentions=0,
                explanation=expl,
                evidence_available=sent != "Not Mentioned",
            )
        )

    return merged


def _build_store_comparison(
    reviews: Sequence[Review],
    aspect_defs: Sequence[AspectDefinition],
) -> List[StoreReviewComparisonItem]:
    """Compare legitimate stored reviews across stores for this exact product."""
    if not reviews:
        return []

    groups: Dict[Tuple[Optional[int], str], List[Review]] = {}
    for r in reviews:
        store_name = r.store.name if (r.store is not None and r.store.name) else (r.source_provider or "Store")
        key = (r.store_id, store_name)
        groups.setdefault(key, []).append(r)

    items: List[StoreReviewComparisonItem] = []
    for (store_id, store_name), group_reviews in groups.items():
        metrics = _compute_deterministic_counts(group_reviews)
        avg_rating, rated_cnt, _ = _compute_rating_stats(group_reviews)
        measured = _measure_aspect_mentions(group_reviews, aspect_defs)

        pos_aspects: List[Tuple[str, int]] = []
        neg_aspects: List[Tuple[str, int]] = []
        for entry in measured.values():
            if entry["mention_count"] == 0:
                continue
            s = _aspect_sentiment_from_counts(entry["pos"], entry["neg"], entry["neu"], entry["mixed"], entry["mention_count"])
            if s == "Positive":
                pos_aspects.append((entry["def"].label, entry["mention_count"]))
            elif s in ("Negative", "Mixed") and entry["neg"] > 0:
                neg_aspects.append((entry["def"].label, entry["neg"]))

        pos_aspects.sort(key=lambda x: x[1], reverse=True)
        neg_aspects.sort(key=lambda x: x[1], reverse=True)

        primary_provider = group_reviews[0].source_provider or "database"
        items.append(
            StoreReviewComparisonItem(
                store_id=store_id,
                store_name=store_name,
                source_provider=primary_provider,
                review_count=metrics["total"],
                average_rating=avg_rating,
                rated_reviews_count=rated_cnt,
                positive_count=metrics["counts"]["Positive"],
                neutral_count=metrics["counts"]["Neutral"],
                mixed_count=metrics["counts"]["Mixed"],
                negative_count=metrics["counts"]["Negative"],
                positive_percentage=metrics["pos_pct"],
                negative_percentage=metrics["neg_pct"],
                overall_sentiment=metrics["overall"],
                top_positive_aspects=[x[0] for x in pos_aspects[:3]],
                top_negative_aspects=[x[0] for x in neg_aspects[:3]],
            )
        )

    items.sort(key=lambda item: (-item.review_count, -(item.average_rating or 0.0)))
    return items


def _cached_ai_product_insights(product: Product) -> Optional[AIProductInsightsResponse]:
    """Read cached AI-Generated Product Insights for this exact product title/version without calling AI."""
    raw_root = product.review_analysis_json if isinstance(product.review_analysis_json, dict) else None
    if not raw_root:
        return None
    cached = raw_root.get("_ai_product_insights")
    if not isinstance(cached, dict):
        return None
    if cached.get("version") not in _ACCEPTED_AI_INSIGHT_VERSIONS or cached.get("title") != product.title:
        return None
    if cached.get("ai_status") != "connected":
        return None

    raw_sum = cached.get("overall_summary") or {}
    gen_at = None
    if cached.get("generated_at"):
        try:
            gen_at = datetime.fromisoformat(str(cached["generated_at"]))
        except ValueError:
            gen_at = None

    raw_aspects = cached.get("aspect_analyses") or []
    parsed_aspects: List[DynamicAspectAnalysis] = []
    for a in raw_aspects:
        if isinstance(a, dict) and a.get("name") and a.get("explanation"):
            parsed_aspects.append(
                DynamicAspectAnalysis(
                    key=_slug_aspect_key(str(a.get("key") or a.get("name"))),
                    name=_sanitize_text_item(str(a.get("name")), 80),
                    sentiment=_normalize_aspect_sentiment(str(a.get("sentiment") or "Neutral")),
                    mention_count=None,
                    explanation=_ensure_sentence(str(a.get("explanation"))),
                    evidence_available=True,
                )
            )

    detected_cat = str(
        cached.get("category_detected")
        or detect_review_category(product.title, product.category, product.specs_json if isinstance(product.specs_json, dict) else None)
    )

    return AIProductInsightsResponse(
        product_id=product.id,
        product_title=product.title,
        category_detected=detected_cat,
        overall_opinion=_ensure_sentence(str(cached.get("overall_opinion") or raw_sum.get("overview") or "")),
        positive_insights=_sanitize_sentence_list(cached.get("positive_insights") or [], limit=5),
        negative_insights=_sanitize_sentence_list(cached.get("negative_insights") or [], limit=5),
        neutral_insights=_sanitize_sentence_list(cached.get("neutral_insights") or [], limit=5),
        aspect_analyses=parsed_aspects,
        overall_summary=AIReviewOverallSummary(
            overview=_sanitize_text_item(raw_sum.get("overview", ""), 550),
            strengths=_sanitize_text_item(raw_sum.get("strengths", ""), 420),
            weaknesses=_sanitize_text_item(raw_sum.get("weaknesses", ""), 420),
            performance=_sanitize_text_item(raw_sum.get("performance", ""), 420),
            build_quality=_sanitize_text_item(raw_sum.get("build_quality", ""), 420),
            value_for_money=_sanitize_text_item(raw_sum.get("value_for_money", ""), 420),
        ),
        final_verdict=_ensure_sentence(str(cached.get("final_verdict") or "")),
        ai_status="connected",
        provider_used=str(cached.get("provider_used") or "gemini"),
        model_used=str(cached.get("model_used") or "unknown"),
        fallback_triggered=bool(cached.get("fallback_triggered", False)),
        cached=True,
        generated_at=gen_at,
    )


def generate_ai_product_review_insights(
    db: Session,
    product_id: int,
    force: bool = False,
    preferred_provider: Optional[str] = "gemini",
    ai_manager: Optional[AIManager] = None,
) -> Optional[AIProductInsightsResponse]:
    """Generate (or return cached) category-aware, sentence-based AI-Generated Product Insights via Gemini.

    NEVER fabricates genuine customer reviews, customer counts, or ratings.
    """
    product = db.scalars(
        select(Product).options(joinedload(Product.prices)).where(Product.id == product_id)
    ).unique().first()
    if not product:
        return None

    detected_cat = detect_review_category(
        product.title,
        raw_category=product.category,
        specs=product.specs_json if isinstance(product.specs_json, dict) else None,
    )
    expected_aspect_defs = get_aspects_for_category(detected_cat)
    expected_aspect_names = [a.label for a in expected_aspect_defs]

    if not force:
        existing = _cached_ai_product_insights(product)
        if existing is not None:
            return existing

    valid_prices = [
        p.current_price for p in (product.prices or []) if p.current_price is not None and p.current_price >= 1.0
    ]
    lowest_price = min(valid_prices) if valid_prices else None

    mgr = ai_manager or get_ai_manager()
    from services.spec_service import _extract_verified_map

    verified_specs = _extract_verified_map(product.specs_json if isinstance(product.specs_json, dict) else {})
    prompt = build_ai_product_review_insights_prompt(
        product_title=product.title,
        brand=product.brand,
        category=detected_cat,
        specs=verified_specs,
        price_inr=lowest_price,
        description=product.description,
        expected_aspects=expected_aspect_names,
    )

    ai_res = mgr.generate(
        AIRequest(
            messages=[AIMessage(role="user", content=prompt)],
            system_instruction=AI_INSIGHTS_SYSTEM_PROMPT,
            response_schema=AI_PRODUCT_REVIEW_INSIGHTS_SCHEMA,
            max_tokens=1400,
            temperature=0.25,
        ),
        preferred_provider=preferred_provider or "gemini",
    )

    if ai_res.status != "connected" or not ai_res.text:
        return AIProductInsightsResponse(
            product_id=product.id,
            product_title=product.title,
            category_detected=detected_cat,
            ai_status=ai_res.status,
            provider_used=ai_res.provider_used,
            model_used=ai_res.model_used,
            fallback_triggered=ai_res.fallback_triggered,
            cached=False,
            notice=ai_res.error_reason
            or "Gemini API is not configured. Configure GEMINI_API_KEY in backend/.env to generate AI Product Insights.",
        )

    parsed = parse_structured_model(ai_res.text, _AIProductInsightsPayload)
    if parsed is None or (
        not parsed.positive_insights and not parsed.negative_insights and not parsed.neutral_insights
    ):
        return AIProductInsightsResponse(
            product_id=product.id,
            product_title=product.title,
            category_detected=detected_cat,
            ai_status="invalid_ai_json",
            provider_used=ai_res.provider_used,
            model_used=ai_res.model_used,
            fallback_triggered=ai_res.fallback_triggered,
            cached=False,
            notice="AI returned an incomplete insights response. Please try regenerating.",
        )

    now = datetime.now(timezone.utc)
    clean_pos = _sanitize_sentence_list(parsed.positive_insights, limit=5)
    clean_neg = _sanitize_sentence_list(parsed.negative_insights, limit=5)
    clean_neu = _sanitize_sentence_list(parsed.neutral_insights, limit=4)
    clean_summary = AIReviewOverallSummary(
        overview=_ensure_sentence(parsed.overall_summary.overview),
        strengths=_ensure_sentence(parsed.overall_summary.strengths),
        weaknesses=_ensure_sentence(parsed.overall_summary.weaknesses),
        performance=_ensure_sentence(parsed.overall_summary.performance),
        build_quality=_ensure_sentence(parsed.overall_summary.build_quality),
        value_for_money=_ensure_sentence(parsed.overall_summary.value_for_money),
    )
    overall_opinion = _ensure_sentence(parsed.overall_opinion) or clean_summary.overview
    final_verdict = _ensure_sentence(parsed.final_verdict) or clean_summary.value_for_money

    clean_aspects: List[DynamicAspectAnalysis] = []
    seen_aspect_keys = set()
    for a in parsed.aspect_analyses or []:
        name = _sanitize_text_item(a.name, 80)
        expl = _ensure_sentence(a.explanation)
        if not name or not expl:
            continue
        key = _slug_aspect_key(name)
        if key in seen_aspect_keys:
            continue
        seen_aspect_keys.add(key)
        clean_aspects.append(
            DynamicAspectAnalysis(
                key=key,
                name=name,
                sentiment=_normalize_aspect_sentiment(a.sentiment),
                mention_count=None,
                explanation=expl,
                evidence_available=True,
            )
        )

    existing_root = dict(product.review_analysis_json) if isinstance(product.review_analysis_json, dict) else {}
    existing_root["_ai_product_insights"] = {
        "version": AI_INSIGHTS_VERSION,
        "title": product.title,
        "category_detected": detected_cat,
        "overall_opinion": overall_opinion,
        "positive_insights": clean_pos,
        "negative_insights": clean_neg,
        "neutral_insights": clean_neu,
        "aspect_analyses": [a.model_dump() for a in clean_aspects],
        "overall_summary": clean_summary.model_dump(),
        "final_verdict": final_verdict,
        "ai_status": "connected",
        "provider_used": ai_res.provider_used,
        "model_used": ai_res.model_used,
        "fallback_triggered": ai_res.fallback_triggered,
        "generated_at": now.isoformat(),
    }
    product.review_analysis_json = existing_root
    db.flush()

    return AIProductInsightsResponse(
        product_id=product.id,
        product_title=product.title,
        category_detected=detected_cat,
        overall_opinion=overall_opinion,
        positive_insights=clean_pos,
        negative_insights=clean_neg,
        neutral_insights=clean_neu,
        aspect_analyses=clean_aspects,
        overall_summary=clean_summary,
        final_verdict=final_verdict,
        ai_status="connected",
        provider_used=ai_res.provider_used,
        model_used=ai_res.model_used,
        fallback_triggered=ai_res.fallback_triggered,
        cached=False,
        generated_at=now,
    )


def normalize_sentiment_label(raw: Optional[str]) -> str:
    """Normalize sentiment label into one of the five canonical labels."""
    if not raw:
        return "Unknown"
    low = raw.strip().lower()
    mapping = {
        "positive": "Positive",
        "negative": "Negative",
        "neutral": "Neutral",
        "mixed": "Mixed",
        "unknown": "Unknown",
    }
    return mapping.get(low, "Unknown")


def compute_review_content_hash(title: Optional[str], content: str) -> str:
    """Compute a deterministic SHA-256 fingerprint for deduplicating review text."""
    normalized = f"{(title or '').strip().lower()}||{(content or '').strip().lower()}"
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _sanitize_text_item(text: str, max_len: int = 320) -> str:
    cleaned = re.sub(r"[\x00-\x1f\x7f]+", " ", str(text or "")).strip()
    return cleaned[:max_len]


def _sanitize_str_list(items: List[str], limit: int = 8) -> List[str]:
    out: List[str] = []
    seen = set()
    for item in items or []:
        cleaned = _sanitize_text_item(item, 320)
        if cleaned and cleaned.lower() not in seen:
            seen.add(cleaned.lower())
            out.append(cleaned)
        if len(out) >= limit:
            break
    return out


def _sanitize_sentence_list(items: List[str], limit: int = 6) -> List[str]:
    out: List[str] = []
    seen = set()
    for item in items or []:
        cleaned = _ensure_sentence(str(item or ""))
        if cleaned and cleaned.lower() not in seen:
            seen.add(cleaned.lower())
            out.append(cleaned)
        if len(out) >= limit:
            break
    return out


def _clean_review_payload_for_ai(review: Review) -> dict:
    """Package untrusted review fields strictly as plain text dictionary entries."""
    payload: Dict[str, Any] = {
        "id": review.id,
        "title": _sanitize_text_item(review.title or "", 180),
        "content": _sanitize_text_item(review.content or "", 1200),
        "source_provider": review.source_provider,
    }
    if review.rating is not None:
        payload["rating"] = float(review.rating)
    if review.store is not None and review.store.name:
        payload["store"] = review.store.name
    return payload


def _reviews_fingerprint(reviews: List[Review], version: str) -> str:
    parts = sorted(
        f"{r.id}:{r.content_hash or compute_review_content_hash(r.title, r.content)}:{normalize_sentiment_label(r.sentiment_label)}:{r.analysis_version or ''}"
        for r in reviews
    )
    return hashlib.sha256(f"{REVIEW_INTEL_FORMAT_VERSION}:{version}||{'|'.join(parts)}".encode("utf-8")).hexdigest()


def store_reviews_deduplicated(
    db: Session,
    product_id: int,
    reviews_data: List[Dict[str, Any]],
) -> Tuple[int, int]:
    """Store genuine customer reviews while preventing duplicates via hash/external ID.

    Preserves original review content, stores author_name only when supplied, and sets
    is_verified_purchase only when explicitly supplied by the upstream source.
    """
    existing_hashes = {
        row
        for row in db.scalars(
            select(Review.content_hash).where(
                Review.product_id == product_id,
                Review.content_hash.is_not(None),
            )
        ).all()
        if row
    }
    existing_ext_ids = {
        row
        for row in db.scalars(
            select(Review.external_review_id).where(
                Review.product_id == product_id,
                Review.external_review_id.is_not(None),
            )
        ).all()
        if row
    }

    inserted = 0
    skipped = 0
    now = datetime.now(timezone.utc)

    for entry in reviews_data:
        raw_content = entry.get("content")
        if raw_content is None or not str(raw_content).strip():
            skipped += 1
            continue

        title = entry.get("title")
        if title is not None:
            title = str(title).strip()[:200] or None

        original_content = str(raw_content)
        c_hash = compute_review_content_hash(title, original_content)
        ext_id = str(entry["external_review_id"]).strip()[:128] if entry.get("external_review_id") else None

        if c_hash in existing_hashes or (ext_id and ext_id in existing_ext_ids):
            skipped += 1
            continue

        raw_author = entry.get("author_name")
        author_name = str(raw_author).strip()[:120] if raw_author and str(raw_author).strip() else None

        verified_flag = entry.get("is_verified_purchase")
        if verified_flag is not None:
            verified_flag = bool(verified_flag)

        rating_val = entry.get("rating")
        if rating_val is not None:
            rating_val = max(0.0, min(5.0, float(rating_val)))

        db.add(
            Review(
                product_id=product_id,
                store_id=entry.get("store_id"),
                user_id=entry.get("user_id"),
                product_price_id=entry.get("product_price_id"),
                author_name=author_name,
                rating=rating_val,
                title=title,
                content=original_content,
                sentiment_label="Unknown",
                sentiment_score=0.5,
                source_provider=str(entry.get("source_provider") or "database")[:40],
                source_url=str(entry["source_url"])[:1024] if entry.get("source_url") else None,
                external_review_id=ext_id,
                content_hash=c_hash,
                is_verified_purchase=verified_flag,
                published_at=entry.get("published_at"),
                collected_at=entry.get("collected_at") or now,
                analysis_status="pending",
            )
        )
        existing_hashes.add(c_hash)
        if ext_id:
            existing_ext_ids.add(ext_id)
        inserted += 1

    db.flush()
    return inserted, skipped


def _classify_review_text_deterministically(title: Optional[str], content: Optional[str]) -> Dict[str, Any]:
    """Deterministic text-driven sentiment fallback handling short/ambiguous/mixed reviews."""
    combined = f"{title or ''} {content or ''}".strip()
    alpha_chars = re.findall(r"[A-Za-z]+", combined)
    if not combined or len("".join(alpha_chars)) < 3:
        return {
            "sentiment_label": "Unknown",
            "sentiment_score": 0.5,
            "analysis_status": "insufficient",
            "positives": [],
            "negatives": [],
            "aspects": {},
            "reasoning": "Review text is missing or too short to classify reliably.",
        }

    tokens = re.findall(r"[a-zA-Z']+", combined.lower())
    pos_hits: List[str] = []
    neg_hits: List[str] = []

    for i, tok in enumerate(tokens):
        negated = (i > 0 and tokens[i - 1] in NEGATIONS) or (i > 1 and tokens[i - 2] in NEGATIONS)

        if tok in POSITIVE_WORDS:
            if negated:
                neg_hits.append(f"not {tok}")
            else:
                pos_hits.append(tok)
        elif tok in NEGATIVE_WORDS:
            if negated:
                pos_hits.append(f"no {tok}")
            else:
                neg_hits.append(tok)

    p_count = len(pos_hits)
    n_count = len(neg_hits)

    if p_count == 0 and n_count == 0:
        if len(tokens) < 3:
            return {
                "sentiment_label": "Unknown",
                "sentiment_score": 0.5,
                "analysis_status": "insufficient",
                "positives": [],
                "negatives": [],
                "aspects": {},
                "reasoning": "Too few descriptive tokens in review text to determine sentiment.",
            }
        return {
            "sentiment_label": "Neutral",
            "sentiment_score": 0.5,
            "analysis_status": "completed",
            "positives": [],
            "negatives": [],
            "aspects": {},
            "reasoning": "Descriptive review text without explicit positive or negative sentiment cues.",
        }

    if p_count > 0 and n_count > 0:
        ratio = min(p_count, n_count) / max(p_count, n_count)
        if ratio >= 0.45:
            label = "Mixed"
            score = round(0.45 + 0.1 * (p_count / (p_count + n_count)), 2)
        elif p_count > n_count:
            label = "Positive"
            score = round(min(0.88, 0.68 + 0.05 * (p_count - n_count)), 2)
        else:
            label = "Negative"
            score = round(max(0.15, 0.35 - 0.05 * (n_count - p_count)), 2)
    elif p_count > 0:
        label = "Positive"
        score = round(min(0.95, 0.72 + 0.05 * p_count), 2)
    else:
        label = "Negative"
        score = round(max(0.10, 0.30 - 0.05 * n_count), 2)

    aspects: Dict[str, str] = {}
    low_combined = combined.lower()
    for aspect, kws in ASPECT_KEYWORDS.items():
        if any(keyword_matches_text(k, low_combined) for k in kws):
            aspects[aspect] = f"Mentioned in review ({label.lower()} context)"

    return {
        "sentiment_label": label,
        "sentiment_score": score,
        "analysis_status": "completed",
        "positives": list(dict.fromkeys(pos_hits))[:4],
        "negatives": list(dict.fromkeys(neg_hits))[:4],
        "aspects": aspects,
        "reasoning": f"Classified from review text using {p_count} positive and {n_count} negative text cue(s).",
    }


def _extract_themes_and_aspects_deterministically(
    reviews: Sequence[Review],
    product: Optional[Product] = None,
    aspect_defs: Optional[Sequence[AspectDefinition]] = None,
) -> _AIThemesPayload:
    """Derive grounded, natural sentence-based review intelligence strictly from stored review texts."""
    title = product.title if product else "this product"
    if not reviews:
        return _AIThemesPayload(
            overall_opinion=(
                f"Insufficient Review Data: No genuine customer reviews are currently stored for {title}, "
                "so overall customer sentiment cannot be determined yet."
            ),
            positive_feedback=[],
            negative_feedback=[],
            main_positive_themes=[],
            main_negative_themes=[],
            common_complaints=[],
            frequently_appreciated_features=[],
            aspect_analyses=[],
            value_for_money_perception="Not enough customer review data is available to evaluate value for money.",
            customer_satisfaction_summary="Insufficient review data to measure customer satisfaction.",
            final_verdict=(
                f"There are currently no verified customer review records stored for {title}. "
                "Buyers should check back when real reviews are available or consult the clearly labeled AI-Generated Product Insights."
            ),
        )

    eff_aspects = list(aspect_defs) if aspect_defs is not None else (
        _resolve_product_aspects(product, reviews)[1] if product else get_aspects_for_category("General")
    )
    det_aspects = _build_deterministic_aspect_analyses(title, reviews, eff_aspects)
    metrics = _compute_deterministic_counts(reviews)
    avg_rating, rated_cnt, _ = _compute_rating_stats(reviews)

    pos_sentences: List[str] = []
    neg_sentences: List[str] = []
    complaints: List[str] = []
    appreciated: List[str] = []

    for rev in reviews:
        label = normalize_sentiment_label(rev.sentiment_label)
        text = (rev.content or "").strip()
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\s*;\s*", text) if len(s.strip()) >= 14]
        for sent in sentences:
            s_clean = _ensure_sentence(sent)
            pol = _sentence_polarity(s_clean)
            if pol == "Positive":
                appreciated.append(s_clean)
                if label in ("Positive", "Mixed"):
                    pos_sentences.append(s_clean)
            elif pol == "Negative":
                complaints.append(s_clean)
                if label in ("Negative", "Mixed"):
                    neg_sentences.append(s_clean)

    pos_aspect_names = [a.name.lower() for a in det_aspects if a.evidence_available and a.sentiment == "Positive"]
    neg_aspect_names = [a.name.lower() for a in det_aspects if a.evidence_available and a.sentiment in ("Negative", "Mixed")]
    mixed_aspect_names = [a.name.lower() for a in det_aspects if a.evidence_available and a.sentiment == "Mixed"]

    # Build grounded natural sentences for positive/negative feedback if aspect mentions exist
    positive_feedback: List[str] = []
    if pos_aspect_names:
        positive_feedback.append(
            f"Customers frequently appreciate the {title}'s {_join_natural_list(pos_aspect_names[:4])}."
        )
    for s in _sanitize_sentence_list(pos_sentences or appreciated, limit=4):
        if len(positive_feedback) < 5:
            positive_feedback.append(s)

    negative_feedback: List[str] = []
    if neg_aspect_names:
        negative_feedback.append(
            f"Some customers raised concerns or mixed opinions regarding {_join_natural_list(neg_aspect_names[:4])}."
        )
    for s in _sanitize_sentence_list(neg_sentences or complaints, limit=4):
        if len(negative_feedback) < 5:
            negative_feedback.append(s)

    # Compose overall customer opinion paragraph
    rev_word = "review" if metrics["total"] == 1 else "reviews"
    rating_clause = f" with an average rating of {avg_rating:.1f} out of 5 across {rated_cnt} rated {rev_word}" if avg_rating is not None else ""
    overall_label = metrics["overall"].lower()
    if overall_label == "insufficient data":
        overall_opinion = (
            f"Available customer reviews for {title} ({metrics['total']} {rev_word}) do not contain enough descriptive detail "
            "to establish a clear overall sentiment yet."
        )
    elif overall_label == "positive":
        praise_clause = f" for its {_join_natural_list(pos_aspect_names[:3])}" if pos_aspect_names else ""
        caveat_clause = f" However, some users note concerns regarding {_join_natural_list(neg_aspect_names[:2])}." if neg_aspect_names else ""
        overall_opinion = (
            f"Customers generally respond positively to {title}{rating_clause}, based on {metrics['total']} available {rev_word}{praise_clause}.{caveat_clause}"
        )
    elif overall_label == "negative":
        issue_clause = f", particularly pointing out {_join_natural_list(neg_aspect_names[:3])}" if neg_aspect_names else ""
        overall_opinion = (
            f"Customer feedback for {title} is largely critical{rating_clause}, based on {metrics['total']} available {rev_word}{issue_clause}."
        )
    elif overall_label == "mixed":
        both_clause = ""
        if pos_aspect_names and neg_aspect_names:
            both_clause = (
                f" Reviewers appreciate {_join_natural_list(pos_aspect_names[:2])}, "
                f"while raising concerns about {_join_natural_list(neg_aspect_names[:2])}."
            )
        overall_opinion = (
            f"Customer opinions on {title} are mixed{rating_clause}, based on {metrics['total']} available {rev_word}.{both_clause}"
        )
    else:
        overall_opinion = (
            f"Customer feedback for {title} is mostly neutral{rating_clause}, based on {metrics['total']} available {rev_word}."
        )

    # Value for money & satisfaction sentences
    vfm_aspect = next((a for a in det_aspects if a.key == "value_for_money" and a.evidence_available), None)
    vfm_sentence = (
        vfm_aspect.explanation
        if vfm_aspect
        else "Available customer reviews do not specifically discuss value for money yet."
    )
    satisfaction_sentence = (
        f"Across {metrics['total']} available {rev_word}, {metrics['pos_pct']}% express positive sentiment, "
        f"{metrics['neu_pct']}% neutral sentiment, and {metrics['neg_pct']}% negative sentiment."
    )

    # Final verdict paragraph
    if metrics["total"] < MIN_RECOMMENDED_REVIEWS:
        verdict = (
            f"Because only {metrics['total']} customer {rev_word} are currently available for {title}, "
            "prospective buyers should treat these early findings cautiously until more verified reviews are collected."
        )
    elif overall_label == "positive":
        caveat = (
            f" Buyers who prioritize {_join_natural_list(neg_aspect_names[:2])} should still review those specific complaints before purchasing."
            if neg_aspect_names
            else ""
        )
        verdict = (
            f"Overall, customers appear satisfied with {title} based on {metrics['total']} stored {rev_word}.{caveat}"
        )
    elif overall_label == "mixed":
        verdict = (
            f"Satisfaction with {title} is mixed across {metrics['total']} stored {rev_word}, "
            f"making it worth weighing the praised strengths against reported trade-offs in {_join_natural_list((mixed_aspect_names or neg_aspect_names)[:2] or ['certain areas'])}."
        )
    else:
        verdict = (
            f"Prospective buyers considering {title} should carefully read the individual customer feedback across the {metrics['total']} available {rev_word} before deciding."
        )

    # Populate legacy 6 aspect strings with natural sentences
    def _legacy_aspect_str(keys: Tuple[str, ...]) -> str:
        matched = [a.explanation for a in det_aspects if a.key in keys and a.evidence_available]
        if matched:
            return matched[0]
        # Scan legacy keyword map directly if category uses different keys
        legacy_key = keys[0]
        kws = ASPECT_KEYWORDS.get(legacy_key, ())
        hits = []
        for rev in reviews:
            for sent in re.split(r"(?<=[.!?])\s+|\s*;\s*", rev.content or ""):
                s = _ensure_sentence(sent)
                if len(s) >= 14 and any(keyword_matches_text(k, s.lower()) for k in kws):
                    hits.append(s)
                    break
        return hits[0] if hits else "Not mentioned in available reviews."

    return _AIThemesPayload(
        overall_opinion=overall_opinion,
        positive_feedback=positive_feedback,
        negative_feedback=negative_feedback,
        main_positive_themes=positive_feedback[:5],
        main_negative_themes=negative_feedback[:5],
        common_complaints=_sanitize_sentence_list(complaints, limit=5),
        frequently_appreciated_features=_sanitize_sentence_list(appreciated, limit=5),
        aspect_analyses=[
            _AIAspectItem(name=a.name, sentiment=a.sentiment, explanation=a.explanation)
            for a in det_aspects
        ],
        value_for_money_perception=vfm_sentence,
        customer_satisfaction_summary=satisfaction_sentence,
        final_verdict=verdict,
        durability=_legacy_aspect_str(("durability",)),
        performance=_legacy_aspect_str(("performance", "processor_performance", "washing_performance", "cooling_performance", "picture_quality", "sound_quality", "image_quality")),
        battery=_legacy_aspect_str(("battery", "battery_life", "charging_speed")),
        build_quality=_legacy_aspect_str(("build_quality", "material_quality", "fabric_quality", "design")),
        value_for_money=_legacy_aspect_str(("value_for_money",)),
        reliability=_legacy_aspect_str(("reliability", "heating")),
        recurring_issues=_sanitize_sentence_list(complaints, limit=4),
    )


def _review_to_item_response(rev: Review) -> ReviewItemResponse:
    return ReviewItemResponse(
        id=rev.id,
        product_id=rev.product_id,
        store_id=rev.store_id,
        store_name=rev.store.name if rev.store else None,
        user_id=rev.user_id,
        product_price_id=rev.product_price_id,
        author_name=rev.author_name,
        rating=rev.rating,
        title=rev.title,
        content=rev.content,
        sentiment_label=normalize_sentiment_label(rev.sentiment_label),
        sentiment_score=float(rev.sentiment_score),
        source_provider=rev.source_provider,
        source_url=rev.source_url,
        is_verified_purchase=rev.is_verified_purchase,
        published_at=rev.published_at,
        collected_at=rev.collected_at,
        analysis_status=rev.analysis_status,
        analysis_version=rev.analysis_version,
        sentiment_model=rev.sentiment_model,
        analyzed_at=rev.analyzed_at,
    )


def list_product_reviews(
    db: Session,
    product_id: int,
    sentiment: Optional[str] = None,
    star_rating: Optional[int] = None,
    search: Optional[str] = None,
    store_id: Optional[int] = None,
    sort_by: str = "date_desc",
    page: int = 1,
    page_size: int = 10,
) -> Optional[ReviewListResponse]:
    """Return paginated customer reviews with sentiment/star/store/search filtering and sorting."""
    product = db.get(Product, product_id)
    if not product:
        return None

    all_reviews_meta = list(
        db.scalars(
            select(Review).options(joinedload(Review.store)).where(Review.product_id == product_id)
        ).unique().all()
    )

    counts: Dict[str, int] = {lbl: 0 for lbl in CANONICAL_LABELS}
    rating_counts: Dict[str, int] = {"5": 0, "4": 0, "3": 0, "2": 0, "1": 0}
    store_map: Dict[int, StoreOption] = {}

    for r in all_reviews_meta:
        canon = normalize_sentiment_label(r.sentiment_label)
        counts[canon] = counts.get(canon, 0) + 1
        bucket = _star_bucket(r.rating)
        if bucket is not None:
            rating_counts[str(bucket)] += 1
        if r.store_id is not None and r.store is not None:
            if r.store_id not in store_map:
                store_map[r.store_id] = StoreOption(store_id=r.store_id, store_name=r.store.name, review_count=0)
            store_map[r.store_id].review_count += 1

    base_where = [Review.product_id == product_id]
    if sentiment and sentiment.strip().lower() != "all":
        canon_filter = normalize_sentiment_label(sentiment)
        base_where.append(func.lower(Review.sentiment_label) == canon_filter.lower())
    if star_rating is not None and 1 <= star_rating <= 5:
        if star_rating == 5:
            base_where.append(Review.rating >= 4.5)
        elif star_rating == 1:
            base_where.append(Review.rating > 0, )
            base_where.append(Review.rating < 1.5)
        else:
            base_where.append(Review.rating >= (star_rating - 0.5))
            base_where.append(Review.rating < (star_rating + 0.5))
    if store_id is not None:
        base_where.append(Review.store_id == store_id)
    if search and search.strip():
        needle = f"%{search.strip()}%"
        base_where.append(
            or_(
                Review.content.ilike(needle),
                Review.title.ilike(needle),
                Review.author_name.ilike(needle),
            )
        )

    total = int(db.scalar(select(func.count(Review.id)).where(*base_where)) or 0)
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1

    eff_date = func.coalesce(Review.published_at, Review.collected_at)
    stmt = select(Review).options(joinedload(Review.store)).where(*base_where)
    if sort_by == "date_asc":
        stmt = stmt.order_by(eff_date.asc(), Review.id.asc())
    elif sort_by == "rating_desc":
        stmt = stmt.order_by(case((Review.rating.is_(None), 1), else_=0), desc(Review.rating), Review.id.desc())
    elif sort_by == "rating_asc":
        stmt = stmt.order_by(case((Review.rating.is_(None), 1), else_=0), Review.rating.asc(), Review.id.desc())
    else:
        stmt = stmt.order_by(desc(eff_date), Review.id.desc())

    offset = (page - 1) * page_size
    rows = list(db.scalars(stmt.offset(offset).limit(page_size)).unique().all())

    return ReviewListResponse(
        product_id=product.id,
        product_title=product.title,
        items=[_review_to_item_response(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        sentiment_counts=counts,
        rating_counts=rating_counts,
        available_stores=sorted(store_map.values(), key=lambda s: -s.review_count),
    )


def _classify_reviews_batch(
    reviews_to_classify: List[Review],
    settings: Settings,
    preferred_provider: Optional[str] = None,
    ai_manager: Optional[AIManager] = None,
) -> Tuple[str, str, bool]:
    """Classify unanalyzed/stale reviews via AIManager or deterministic text fallback."""
    now = datetime.now(timezone.utc)
    version = settings.review_analysis_version

    informative: List[Review] = []
    for rev in reviews_to_classify:
        if not rev.content_hash:
            rev.content_hash = compute_review_content_hash(rev.title, rev.content)
        det = _classify_review_text_deterministically(rev.title, rev.content)
        if det["analysis_status"] == "insufficient":
            rev.sentiment_label = "Unknown"
            rev.sentiment_score = 0.5
            rev.analysis_status = "insufficient"
            rev.analysis_version = version
            rev.sentiment_model = "deterministic-validation"
            rev.analysis_summary_json = det
            rev.analyzed_at = now
        else:
            informative.append(rev)

    if not informative:
        return "none", "none", False

    mgr = ai_manager or get_ai_manager()
    ai_by_id: Dict[int, _AISentimentItem] = {}
    provider_used = "deterministic-text"
    model_used = "lexicon-aspect-v2"
    fallback_triggered = False

    for idx in range(0, len(informative), 15):
        chunk = informative[idx : idx + 15]
        prompt_payload = [_clean_review_payload_for_ai(r) for r in chunk]
        ai_res = mgr.generate(
            AIRequest(
                messages=[AIMessage(role="user", content=build_review_sentiment_prompt(prompt_payload))],
                system_instruction=UNTRUSTED_REVIEW_SYSTEM_PROMPT,
                max_tokens=900,
                temperature=0.1,
                response_schema=None,
            ),
            preferred_provider=preferred_provider,
        )
        if ai_res.status == "connected" and ai_res.text:
            parsed = parse_structured_model(ai_res.text, _AISentimentBatch)
            if parsed and parsed.reviews:
                provider_used = ai_res.provider_used
                model_used = ai_res.model_used
                fallback_triggered = fallback_triggered or ai_res.fallback_triggered
                for item in parsed.reviews:
                    ai_by_id[item.id] = item

    for rev in informative:
        ai_item = ai_by_id.get(rev.id)
        if ai_item is not None:
            canon = normalize_sentiment_label(ai_item.sentiment_label)
            summary = {
                "sentiment_label": canon,
                "sentiment_score": round(max(0.0, min(1.0, ai_item.sentiment_score)), 2),
                "positives": _sanitize_str_list(ai_item.positives, limit=4),
                "negatives": _sanitize_str_list(ai_item.negatives, limit=4),
                "aspects": {
                    _sanitize_text_item(k, 40): _sanitize_text_item(v, 180)
                    for k, v in (ai_item.aspects or {}).items()
                },
                "reasoning": _sanitize_text_item(ai_item.reasoning, 260),
                "provider_used": provider_used,
            }
            rev.sentiment_label = canon
            rev.sentiment_score = summary["sentiment_score"]
            rev.analysis_status = "completed"
            rev.analysis_version = version
            rev.sentiment_model = f"{provider_used}:{model_used}"[:80]
            rev.analysis_summary_json = summary
            rev.analyzed_at = now
        else:
            det = _classify_review_text_deterministically(rev.title, rev.content)
            det["provider_used"] = "deterministic-text"
            rev.sentiment_label = det["sentiment_label"]
            rev.sentiment_score = det["sentiment_score"]
            rev.analysis_status = det["analysis_status"]
            rev.analysis_version = version
            rev.sentiment_model = "lexicon-aspect-v2"
            rev.analysis_summary_json = det
            rev.analyzed_at = now

    return provider_used, model_used, fallback_triggered


def analyze_single_review(
    db: Session,
    review_id: int,
    force: bool = False,
    preferred_provider: Optional[str] = None,
    ai_manager: Optional[AIManager] = None,
) -> Optional[ReviewSingleAnalysisResponse]:
    """Return cached or freshly analyzed sentiment for a single review."""
    review = db.get(Review, review_id)
    if not review:
        return None

    settings = get_settings()
    version = settings.review_analysis_version
    current_hash = compute_review_content_hash(review.title, review.content)

    cache_valid = (
        not force
        and review.content_hash == current_hash
        and review.analysis_version == version
        and review.analysis_status in ("completed", "insufficient")
        and review.analyzed_at is not None
        and review.analysis_summary_json is not None
    )

    if cache_valid:
        summary = review.analysis_summary_json or {}
        return ReviewSingleAnalysisResponse(
            review_id=review.id,
            product_id=review.product_id,
            sentiment_label=normalize_sentiment_label(review.sentiment_label),
            sentiment_score=float(review.sentiment_score),
            analysis_status=review.analysis_status,
            analysis_version=review.analysis_version,
            sentiment_model=review.sentiment_model,
            provider_used=str(summary.get("provider_used") or "cached"),
            fallback_triggered=False,
            analyzed_at=review.analyzed_at,
            cached=True,
            positives=list(summary.get("positives") or []),
            negatives=list(summary.get("negatives") or []),
            aspects=dict(summary.get("aspects") or {}),
            reasoning=str(summary.get("reasoning") or ""),
            original_rating=review.rating,
            published_at=review.published_at,
        )

    review.content_hash = current_hash
    prov_used, _, fb = _classify_reviews_batch(
        [review],
        settings=settings,
        preferred_provider=preferred_provider,
        ai_manager=ai_manager,
    )
    db.flush()

    summary = review.analysis_summary_json or {}
    return ReviewSingleAnalysisResponse(
        review_id=review.id,
        product_id=review.product_id,
        sentiment_label=normalize_sentiment_label(review.sentiment_label),
        sentiment_score=float(review.sentiment_score),
        analysis_status=review.analysis_status,
        analysis_version=review.analysis_version,
        sentiment_model=review.sentiment_model,
        provider_used=prov_used,
        fallback_triggered=fb,
        analyzed_at=review.analyzed_at,
        cached=False,
        positives=list(summary.get("positives") or []),
        negatives=list(summary.get("negatives") or []),
        aspects=dict(summary.get("aspects") or {}),
        reasoning=str(summary.get("reasoning") or ""),
        original_rating=review.rating,
        published_at=review.published_at,
    )


def _compute_deterministic_counts(reviews: Sequence[Review]) -> Dict[str, Any]:
    total = len(reviews)
    counts = {lbl: 0 for lbl in CANONICAL_LABELS}
    for r in reviews:
        lbl = normalize_sentiment_label(r.sentiment_label)
        counts[lbl] = counts.get(lbl, 0) + 1

    if total == 0:
        return {
            "total": 0,
            "counts": counts,
            "pos_pct": 0.0,
            "neg_pct": 0.0,
            "neu_pct": 0.0,
            "overall": "Insufficient Data",
        }

    pos_pct = round((counts["Positive"] / total) * 100.0, 1)
    neg_pct = round((counts["Negative"] / total) * 100.0, 1)
    neu_pct = round((counts["Neutral"] / total) * 100.0, 1)

    informative_total = total - counts["Unknown"]
    if informative_total <= 0:
        overall = "Insufficient Data"
    else:
        pos_share = counts["Positive"] / informative_total
        neg_share = counts["Negative"] / informative_total
        if pos_share >= 0.55 and pos_share > neg_share:
            overall = "Positive"
        elif neg_share >= 0.55 and neg_share > pos_share:
            overall = "Negative"
        elif counts["Mixed"] > 0 or (pos_share > 0.25 and neg_share > 0.25):
            overall = "Mixed"
        elif counts["Neutral"] >= max(counts["Positive"], counts["Negative"]):
            overall = "Neutral"
        else:
            overall = "Positive" if counts["Positive"] >= counts["Negative"] else "Negative"

    return {
        "total": total,
        "counts": counts,
        "pos_pct": pos_pct,
        "neg_pct": neg_pct,
        "neu_pct": neu_pct,
        "overall": overall,
    }


def _determine_data_availability(reviews: Sequence[Review]) -> str:
    n = len(reviews)
    if n == 0:
        return "zero_reviews"
    informative = sum(1 for r in reviews if normalize_sentiment_label(r.sentiment_label) != "Unknown")
    if n < MIN_RECOMMENDED_REVIEWS or informative < MIN_RECOMMENDED_REVIEWS:
        return "insufficient_reviews"
    return "available"


def _build_limitations_list(reviews: Sequence[Review], ai_status: str) -> List[str]:
    limitations: List[str] = []
    n = len(reviews)
    if n == 0:
        limitations.append("No individual customer review records are stored yet for this product.")
        return limitations
    if n < MIN_RECOMMENDED_REVIEWS:
        limitations.append(
            f"Insufficient review sample ({n} review(s)); sentiment statistics and summaries reflect only the limited stored reviews."
        )
    elif n < 5:
        limitations.append(
            f"Small review sample ({n} review(s)); sentiment percentages reflect stored reviews only."
        )
    verified_count = sum(1 for r in reviews if r.is_verified_purchase is True)
    if verified_count == 0:
        limitations.append("No reviews in the current dataset carry an explicit verified-purchase confirmation.")
    seed_count = sum(1 for r in reviews if r.source_provider == "database")
    if seed_count > 0:
        limitations.append("Includes stored catalog/database reviews; does not scrape unauthorized external websites.")
    if ai_status != "connected":
        limitations.append("AI synthesis was unavailable or unconfigured; natural sentence summaries were generated deterministically from stored review text.")
    return limitations


def _build_response_from_themes(
    product: Product,
    reviews: Sequence[Review],
    themes: _AIThemesPayload,
    category: str,
    aspect_defs: Sequence[AspectDefinition],
    cached: bool,
    provider_used: str,
    model_used: str,
    ai_status: str,
    src_mode: str,
    fallback_triggered: bool,
    limitations: List[str],
    analysis_version: Optional[str],
    analysis_timestamp: Optional[datetime],
) -> ReviewIntelligenceResponse:
    metrics = _compute_deterministic_counts(reviews)
    avg_rating, rated_cnt, rating_dist = _compute_rating_stats(reviews)
    data_avail = _determine_data_availability(reviews)
    merged_aspects = (
        _merge_ai_and_measured_aspects(product.title, reviews, aspect_defs, themes.aspect_analyses)
        if reviews
        else []
    )
    det_fallback = _extract_themes_and_aspects_deterministically(reviews, product, aspect_defs)

    overall_opinion = _ensure_sentence(themes.overall_opinion) or det_fallback.overall_opinion
    pos_feedback = _sanitize_sentence_list(themes.positive_feedback or themes.main_positive_themes or det_fallback.positive_feedback, limit=6)
    neg_feedback = _sanitize_sentence_list(themes.negative_feedback or themes.main_negative_themes or det_fallback.negative_feedback, limit=6)
    vfm_perception = _ensure_sentence(themes.value_for_money_perception) or det_fallback.value_for_money_perception
    satisfaction = _ensure_sentence(themes.customer_satisfaction_summary) or det_fallback.customer_satisfaction_summary
    final_verdict = _ensure_sentence(themes.final_verdict) or det_fallback.final_verdict

    # Preserve exact theme text returned by AI for backwards compatibility when populated
    pos_themes = _sanitize_str_list(themes.main_positive_themes or pos_feedback, limit=6)
    neg_themes = _sanitize_str_list(themes.main_negative_themes or neg_feedback, limit=6)
    common_complaints = _sanitize_str_list(themes.common_complaints or neg_feedback, limit=6)
    appreciated = _sanitize_str_list(themes.frequently_appreciated_features or pos_feedback, limit=6)

    store_comp = _build_store_comparison(reviews, aspect_defs) if reviews else []

    return ReviewIntelligenceResponse(
        product_id=product.id,
        product_title=product.title,
        category_detected=category,
        status="insufficient_data" if not reviews else "completed",
        data_availability=data_avail,
        total_reviews_analyzed=metrics["total"],
        average_rating=avg_rating,
        rated_reviews_count=rated_cnt,
        rating_distribution=rating_dist,
        catalog_aggregate_rating=float(product.rating) if product.rating is not None else None,
        catalog_aggregate_review_count=int(product.review_count or 0),
        positive_count=metrics["counts"]["Positive"],
        negative_count=metrics["counts"]["Negative"],
        neutral_count=metrics["counts"]["Neutral"],
        mixed_count=metrics["counts"]["Mixed"],
        unknown_count=metrics["counts"]["Unknown"],
        positive_sentiment_percentage=metrics["pos_pct"],
        negative_sentiment_percentage=metrics["neg_pct"],
        neutral_sentiment_percentage=metrics["neu_pct"],
        overall_sentiment=metrics["overall"],
        overall_opinion=overall_opinion,
        positive_feedback=pos_feedback,
        negative_feedback=neg_feedback,
        main_positive_themes=pos_themes,
        main_negative_themes=neg_themes,
        common_complaints=common_complaints,
        frequently_appreciated_features=appreciated,
        aspect_analyses=merged_aspects,
        aspect_feedback=AspectFeedbackSummary(
            durability=themes.durability or det_fallback.durability,
            performance=themes.performance or det_fallback.performance,
            battery=themes.battery or det_fallback.battery,
            build_quality=themes.build_quality or det_fallback.build_quality,
            value_for_money=themes.value_for_money or det_fallback.value_for_money,
            reliability=themes.reliability or det_fallback.reliability,
            recurring_issues=themes.recurring_issues or det_fallback.recurring_issues,
        ),
        value_for_money_perception=vfm_perception,
        customer_satisfaction_summary=satisfaction,
        final_verdict=final_verdict,
        store_comparison=store_comp,
        important_limitations=limitations,
        observed_metrics_source="deterministic_database_aggregation",
        theme_extraction_source="cached" if cached else src_mode,
        analysis_version=analysis_version,
        analysis_timestamp=analysis_timestamp,
        ai_provider_used=provider_used,
        ai_model_used=model_used,
        ai_status=ai_status,
        fallback_triggered=fallback_triggered,
        cached=cached,
        ai_product_insights=_cached_ai_product_insights(product),
    )


def _response_from_cached_product_analysis(
    product: Product,
    reviews: List[Review],
    cached: bool,
) -> ReviewIntelligenceResponse:
    category, aspect_defs = _resolve_product_aspects(product, reviews)
    payload_dict = product.review_analysis_json or {}
    try:
        themes = _AIThemesPayload.model_validate(payload_dict)
    except ValidationError:
        themes = _extract_themes_and_aspects_deterministically(reviews, product, aspect_defs)

    provider_used = str(payload_dict.get("_ai_provider_used") or "none")
    model_used = str(payload_dict.get("_ai_model_used") or "none")
    ai_status = str(payload_dict.get("_ai_status") or "not_requested")
    src_mode = str(payload_dict.get("_theme_extraction_source") or "cached")
    limitations = list(payload_dict.get("_limitations") or _build_limitations_list(reviews, ai_status))

    return _build_response_from_themes(
        product=product,
        reviews=reviews,
        themes=themes,
        category=str(payload_dict.get("_category_detected") or category),
        aspect_defs=aspect_defs,
        cached=cached,
        provider_used=provider_used,
        model_used=model_used,
        ai_status=ai_status,
        src_mode=src_mode,
        fallback_triggered=bool(payload_dict.get("_fallback_triggered", False)),
        limitations=limitations,
        analysis_version=product.review_analysis_version,
        analysis_timestamp=product.review_analyzed_at,
    )


def get_product_review_intelligence(
    db: Session,
    product_id: int,
) -> Optional[ReviewIntelligenceResponse]:
    """Return cached Review Intelligence or deterministic sentence-based summary without calling AI."""
    product = db.scalars(
        select(Product)
        .options(joinedload(Product.reviews).joinedload(Review.store))
        .where(Product.id == product_id)
    ).unique().first()
    if not product:
        return None

    reviews = list(product.reviews or [])
    category, aspect_defs = _resolve_product_aspects(product, reviews)

    settings = get_settings()
    version = settings.review_analysis_version
    current_fp = _reviews_fingerprint(reviews, version)

    if (
        reviews
        and product.review_analysis_fingerprint == current_fp
        and product.review_analysis_version == version
        and product.review_analysis_json
    ):
        return _response_from_cached_product_analysis(product, reviews, cached=True)

    themes = _extract_themes_and_aspects_deterministically(reviews, product, aspect_defs)
    any_pending = any(r.analysis_status == "pending" for r in reviews)
    limitations = _build_limitations_list(reviews, "not_requested")
    if any_pending:
        limitations.insert(0, "Some reviews have not yet run full sentiment classification; click Analyze Customer Reviews to refresh.")

    res = _build_response_from_themes(
        product=product,
        reviews=reviews,
        themes=themes,
        category=category,
        aspect_defs=aspect_defs,
        cached=False,
        provider_used="none",
        model_used="none",
        ai_status="not_requested",
        src_mode="deterministic_keyword_fallback" if reviews else "none",
        fallback_triggered=False,
        limitations=limitations,
        analysis_version=version,
        analysis_timestamp=product.review_analyzed_at,
    )
    if reviews and any_pending:
        res.status = "pending_analysis"
    return res


def analyze_product_reviews(
    db: Session,
    product_id: int,
    force: bool = False,
    preferred_provider: Optional[str] = None,
    ai_manager: Optional[AIManager] = None,
) -> Optional[ReviewIntelligenceResponse]:
    """Run (or reuse cached) sentiment classification and category-aware sentence-based AI analysis."""
    product = db.scalars(
        select(Product)
        .options(joinedload(Product.reviews).joinedload(Review.store))
        .where(Product.id == product_id)
    ).unique().first()
    if not product:
        return None

    reviews = list(product.reviews or [])
    category, aspect_defs = _resolve_product_aspects(product, reviews)
    settings = get_settings()
    version = settings.review_analysis_version

    # Never call AI or fabricate opinions when zero customer reviews exist!
    if not reviews:
        themes = _extract_themes_and_aspects_deterministically([], product, aspect_defs)
        return _build_response_from_themes(
            product=product,
            reviews=[],
            themes=themes,
            category=category,
            aspect_defs=aspect_defs,
            cached=False,
            provider_used="none",
            model_used="none",
            ai_status="not_requested",
            src_mode="none",
            fallback_triggered=False,
            limitations=_build_limitations_list([], "not_requested"),
            analysis_version=version,
            analysis_timestamp=None,
        )

    for r in reviews:
        if not r.content_hash:
            r.content_hash = compute_review_content_hash(r.title, r.content)

    stale_reviews = [
        r
        for r in reviews
        if force
        or r.analysis_version != version
        or r.analysis_status == "pending"
        or r.analyzed_at is None
    ]

    if stale_reviews:
        _classify_reviews_batch(
            stale_reviews,
            settings=settings,
            preferred_provider=preferred_provider,
            ai_manager=ai_manager,
        )
        db.flush()

    current_fp = _reviews_fingerprint(reviews, version)
    if (
        not force
        and not stale_reviews
        and product.review_analysis_fingerprint == current_fp
        and product.review_analysis_version == version
        and product.review_analysis_json
    ):
        return _response_from_cached_product_analysis(product, reviews, cached=True)

    # Synthesize natural sentence-based insights strictly from actual customer reviews
    mgr = ai_manager or get_ai_manager()
    ai_payload = [_clean_review_payload_for_ai(r) for r in reviews[:30]]
    expected_aspect_names = [a.label for a in aspect_defs]

    ai_res = mgr.generate(
        AIRequest(
            messages=[
                AIMessage(
                    role="user",
                    content=build_review_themes_prompt(
                        product.title,
                        category,
                        ai_payload,
                        expected_aspects=expected_aspect_names,
                    ),
                )
            ],
            system_instruction=UNTRUSTED_REVIEW_SYSTEM_PROMPT,
            max_tokens=1500,
            temperature=0.15,
        ),
        preferred_provider=preferred_provider,
    )

    parsed_themes: Optional[_AIThemesPayload] = None
    if ai_res.status == "connected" and ai_res.text:
        parsed_themes = parse_structured_model(ai_res.text, _AIThemesPayload)

    if parsed_themes is not None:
        det_fallback = _extract_themes_and_aspects_deterministically(reviews, product, aspect_defs)
        themes = _AIThemesPayload(
            overall_opinion=_ensure_sentence(parsed_themes.overall_opinion) or det_fallback.overall_opinion,
            positive_feedback=_sanitize_sentence_list(parsed_themes.positive_feedback or parsed_themes.main_positive_themes or det_fallback.positive_feedback, 6),
            negative_feedback=_sanitize_sentence_list(parsed_themes.negative_feedback or parsed_themes.main_negative_themes or det_fallback.negative_feedback, 6),
            main_positive_themes=_sanitize_str_list(parsed_themes.main_positive_themes or parsed_themes.positive_feedback, 6),
            main_negative_themes=_sanitize_str_list(parsed_themes.main_negative_themes or parsed_themes.negative_feedback, 6),
            common_complaints=_sanitize_str_list(parsed_themes.common_complaints or parsed_themes.negative_feedback, 6),
            frequently_appreciated_features=_sanitize_str_list(parsed_themes.frequently_appreciated_features or parsed_themes.positive_feedback, 6),
            aspect_analyses=parsed_themes.aspect_analyses or det_fallback.aspect_analyses,
            value_for_money_perception=_ensure_sentence(parsed_themes.value_for_money_perception) or det_fallback.value_for_money_perception,
            customer_satisfaction_summary=_ensure_sentence(parsed_themes.customer_satisfaction_summary) or det_fallback.customer_satisfaction_summary,
            final_verdict=_ensure_sentence(parsed_themes.final_verdict) or det_fallback.final_verdict,
            durability=_sanitize_text_item(parsed_themes.durability, 280) or det_fallback.durability,
            performance=_sanitize_text_item(parsed_themes.performance, 280) or det_fallback.performance,
            battery=_sanitize_text_item(parsed_themes.battery, 280) or det_fallback.battery,
            build_quality=_sanitize_text_item(parsed_themes.build_quality, 280) or det_fallback.build_quality,
            value_for_money=_sanitize_text_item(parsed_themes.value_for_money, 280) or det_fallback.value_for_money,
            reliability=_sanitize_text_item(parsed_themes.reliability, 280) or det_fallback.reliability,
            recurring_issues=_sanitize_str_list(parsed_themes.recurring_issues, 5),
        )
        theme_src = "ai_interpreted"
        ai_status = "connected"
        provider_used = ai_res.provider_used
        model_used = ai_res.model_used
        fallback_triggered = ai_res.fallback_triggered
    else:
        themes = _extract_themes_and_aspects_deterministically(reviews, product, aspect_defs)
        theme_src = "deterministic_keyword_fallback"
        ai_status = "invalid_ai_json" if (ai_res.status == "connected") else ai_res.status
        provider_used = ai_res.provider_used
        model_used = ai_res.model_used
        fallback_triggered = ai_res.fallback_triggered

    now = datetime.now(timezone.utc)
    limitations = _build_limitations_list(reviews, ai_status)
    existing_root = product.review_analysis_json if isinstance(product.review_analysis_json, dict) else {}
    stored_json = themes.model_dump()
    if "_ai_product_insights" in existing_root:
        stored_json["_ai_product_insights"] = existing_root["_ai_product_insights"]
    stored_json["_category_detected"] = category
    stored_json["_ai_provider_used"] = provider_used
    stored_json["_ai_model_used"] = model_used
    stored_json["_ai_status"] = ai_status
    stored_json["_fallback_triggered"] = fallback_triggered
    stored_json["_theme_extraction_source"] = theme_src
    stored_json["_limitations"] = limitations

    product.review_analysis_json = stored_json
    product.review_analysis_fingerprint = current_fp
    product.review_analysis_version = version
    product.review_analyzed_at = now
    db.flush()

    return _response_from_cached_product_analysis(product, reviews, cached=False)
