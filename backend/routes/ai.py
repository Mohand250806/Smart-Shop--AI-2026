"""AI provider management and grounded product analysis API routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database.session import get_db
from schemas.ai import (
    AICompareSummaryRequest,
    AICompareSummaryResponse,
    AIExplainProductRequest,
    AIExplainProductResponse,
    AIProviderStatusResponse,
    AIVerifyRequest,
    AIVerifyResponse,
)
from services.ai.ai_manager import AIManager, get_ai_manager
from services.ai.base import AIMessage, AIRequest
from services.ai.prompts import (
    COMPARISON_INSIGHT_SCHEMA,
    PRODUCT_INSIGHT_SCHEMA,
    SHOPPING_SYSTEM_PROMPT,
    build_comparison_prompt,
    build_product_explanation_prompt,
)
from services.catalog_service import compare_products_by_ids, get_product_detail
from utils.rate_limit import enforce_rate_limit

router = APIRouter(prefix="/ai", tags=["AI Integration"])


@router.get("/status", response_model=AIProviderStatusResponse)
def get_ai_status(ai_manager: AIManager = Depends(get_ai_manager)):
    """Return non-secret Groq and Gemini provider status and model configuration."""
    return ai_manager.get_status()


@router.post("/verify", response_model=AIVerifyResponse, dependencies=[Depends(enforce_rate_limit)])
def verify_ai_provider(
    payload: AIVerifyRequest,
    ai_manager: AIManager = Depends(get_ai_manager),
):
    """Verify configured AI provider readiness (and optionally run a live inference check)."""
    status_info = ai_manager.get_status()
    if not payload.run_live_ping:
        order = ai_manager.get_provider_order(payload.provider)
        ready_provider = next((p for p in order if p.is_configured()), None)
        if not ready_provider:
            return AIVerifyResponse(
                status="awaiting_api_configuration",
                provider_used="none",
                model_used="none",
                fallback_triggered=False,
                attempts=[
                    {
                        "provider": p.name,
                        "model": p.model_name,
                        "status": "awaiting_api_configuration",
                    }
                    for p in order
                ],
                message="Neither GROQ_API_KEY nor GEMINI_API_KEY is configured in backend/.env.",
            )
        return AIVerifyResponse(
            status="configured",
            provider_used=ready_provider.name,
            model_used=ready_provider.model_name,
            fallback_triggered=ready_provider.name != status_info["primary_provider"],
            attempts=[{"provider": ready_provider.name, "model": ready_provider.model_name, "status": "configured"}],
            message=f"{ready_provider.name.capitalize()} credentials are configured ({ready_provider.model_name}).",
        )

    res = ai_manager.generate(
        AIRequest(
            messages=[AIMessage(role="user", content="Reply with exact word: READY")],
            system_instruction="You are a diagnostic health responder.",
            max_tokens=128,
            temperature=0.0,
        ),
        preferred_provider=payload.provider,
    )
    return AIVerifyResponse(
        status=res.status,
        provider_used=res.provider_used,
        model_used=res.model_used,
        fallback_triggered=res.fallback_triggered,
        attempts=res.attempts,
        message=res.text.strip() if res.status == "connected" else (res.error_reason or "Verification incomplete."),
    )


@router.post(
    "/explain-product",
    response_model=AIExplainProductResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
def explain_product_with_ai(
    payload: AIExplainProductRequest,
    db: Session = Depends(get_db),
    ai_manager: AIManager = Depends(get_ai_manager),
):
    """Analyze a database product using Groq (primary) or Gemini (secondary) with factual grounding."""
    detail = get_product_detail(db, payload.product_id)
    if not detail:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

    context = {
        "title": detail.title,
        "brand": detail.brand,
        "category": detail.category,
        "description": detail.description,
        "rating": detail.rating,
        "review_count": detail.review_count,
        "lowest_price": detail.lowest_price,
        "highest_price": detail.highest_price,
        "lowest_store": detail.lowest_store_name,
        "currency": detail.currency,
        "specs": detail.specs_json,
        "stores": [
            {
                "store": p.store_name,
                "current_price": p.current_price,
                "original_price": p.original_price,
                "discount_percent": p.discount_percent,
                "availability": p.availability,
            }
            for p in detail.prices
        ],
    }

    ai_res = ai_manager.generate(
        AIRequest(
            messages=[
                AIMessage(
                    role="user",
                    content=build_product_explanation_prompt(context, payload.question),
                )
            ],
            system_instruction=SHOPPING_SYSTEM_PROMPT,
            response_schema=PRODUCT_INSIGHT_SCHEMA,
            max_tokens=700,
        ),
        preferred_provider=payload.preferred_provider,
    )

    if ai_res.status == "connected" and ai_res.parsed_json:
        data = ai_res.parsed_json
        return AIExplainProductResponse(
            product_id=detail.id,
            product_title=detail.title,
            ai_status="connected",
            provider_used=ai_res.provider_used,
            model_used=ai_res.model_used,
            fallback_triggered=ai_res.fallback_triggered,
            summary=str(data.get("summary", ai_res.text[:280])),
            advantages=[str(x) for x in data.get("advantages", [])],
            disadvantages=[str(x) for x in data.get("disadvantages", [])],
            best_for=str(data.get("best_for", "General shoppers")),
            answer=str(data.get("answer", data.get("summary", ""))),
        )

    # Honest factual summary when AI keys are unconfigured or failed
    store_summary = (
        f"Available from ₹{detail.lowest_price:,.0f} on {detail.lowest_store_name}."
        if detail.lowest_price
        else "No store price recorded yet."
    )
    return AIExplainProductResponse(
        product_id=detail.id,
        product_title=detail.title,
        ai_status=ai_res.status,
        provider_used=ai_res.provider_used,
        model_used=ai_res.model_used,
        fallback_triggered=ai_res.fallback_triggered,
        summary=f"{detail.title} by {detail.brand} ({detail.category}). {store_summary}",
        advantages=[
            f"Customer rating {detail.rating}/5 across {detail.review_count} reviews"
            if detail.rating
            else "Listed in verified SMART SHOP catalog",
            f"Lowest store price: {detail.currency} {detail.lowest_price:,.0f}"
            if detail.lowest_price
            else "Multi-store tracking ready",
        ],
        disadvantages=["AI narrative synthesis awaits GROQ_API_KEY or GEMINI_API_KEY configuration."],
        best_for=f"Shoppers comparing {detail.category.lower()} around {detail.brand}",
        answer=store_summary,
        notice=ai_res.error_reason,
    )


@router.post(
    "/compare-summary",
    response_model=AICompareSummaryResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
def compare_products_with_ai(
    payload: AICompareSummaryRequest,
    db: Session = Depends(get_db),
    ai_manager: AIManager = Depends(get_ai_manager),
):
    """Generate an AI-assisted comparison verdict grounded in PostgreSQL products."""
    cmp_data = compare_products_by_ids(db, payload.product_ids)
    if len(cmp_data.products) < 2:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="At least two valid products are required for AI comparison.",
        )

    products_ctx = [
        {
            "id": p.id,
            "title": p.title,
            "brand": p.brand,
            "category": p.category,
            "lowest_price": p.lowest_price,
            "lowest_store": p.lowest_store_name,
            "rating": p.rating,
            "review_count": p.review_count,
            "specs": p.specs_json,
        }
        for p in cmp_data.products
    ]

    ai_res = ai_manager.generate(
        AIRequest(
            messages=[AIMessage(role="user", content=build_comparison_prompt(products_ctx))],
            system_instruction=SHOPPING_SYSTEM_PROMPT,
            response_schema=COMPARISON_INSIGHT_SCHEMA,
            max_tokens=850,
        ),
        preferred_provider=payload.preferred_provider,
    )

    if ai_res.status == "connected" and ai_res.parsed_json:
        data = ai_res.parsed_json
        return AICompareSummaryResponse(
            product_ids=[p.id for p in cmp_data.products],
            ai_status="connected",
            provider_used=ai_res.provider_used,
            model_used=ai_res.model_used,
            fallback_triggered=ai_res.fallback_triggered,
            summary=str(data.get("summary", "")),
            value_winner=str(data.get("value_winner", "")),
            performance_winner=str(data.get("performance_winner", "")),
            buyer_recommendations=list(data.get("buyer_recommendations", [])),
        )

    best_price_prod = next((p for p in cmp_data.products if p.id == cmp_data.best_price_product_id), cmp_data.products[0])
    best_rate_prod = next((p for p in cmp_data.products if p.id == cmp_data.best_rating_product_id), cmp_data.products[0])
    return AICompareSummaryResponse(
        product_ids=[p.id for p in cmp_data.products],
        ai_status=ai_res.status,
        provider_used=ai_res.provider_used,
        model_used=ai_res.model_used,
        fallback_triggered=ai_res.fallback_triggered,
        summary="Deterministic comparison summary generated while AI provider keys are unconfigured.",
        value_winner=best_price_prod.title,
        performance_winner=best_rate_prod.title,
        buyer_recommendations=[
            {
                "buyer_type": "Budget-focused shopper",
                "recommended_product": best_price_prod.title,
                "reason": f"Lowest available price at ₹{best_price_prod.lowest_price:,.0f}"
                if best_price_prod.lowest_price
                else "Competitive option",
            },
            {
                "buyer_type": "Quality & rating priority",
                "recommended_product": best_rate_prod.title,
                "reason": f"Highest customer rating ({best_rate_prod.rating}/5)"
                if best_rate_prod.rating
                else "Top rated in group",
            },
        ],
        notice=ai_res.error_reason,
    )
