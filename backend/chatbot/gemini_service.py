"""Dedicated Gemini AI service for the SMARTSHOP Shopping Copilot."""

import json
import logging
from typing import List, Optional, Tuple

from google import genai
from google.genai import types as genai_types

from config.settings import Settings, get_settings
from chatbot.product_context import CopilotContextBundle, format_inr
from chatbot.response_schema import ChatHistoryItem
from services.ai.base import AIMessage, AIRequest
from services.ai.gemini_provider import GeminiAIProvider

logger = logging.getLogger("smart_shop.chatbot.gemini")

SHOPPING_COPILOT_SYSTEM_PROMPT = """You are SMARTSHOP AI, a knowledgeable, conversational, and expert Shopping Copilot.

Response Style & Structure:
Deliver comprehensive, structured, ChatGPT-style shopping buying guides:

1. When comparing devices or asked 'which is better' / 'which is best':
   Use this exact structured format:

   ### Which one is better for what?

   **[Product 1 Name]** (Verified: ₹[Price] on [Store Name])
   Choose [Product 1] if you want:
   • [Specific advantage / feature 1]
   • [Specific advantage / feature 2]
   • [Specific advantage / feature 3]
   • [Specific advantage / feature 4]

   **[Product 2 Name]** (Verified: ₹[Price] on [Store Name])
   Choose [Product 2] if you want:
   • [Specific advantage / feature 1]
   • [Specific advantage / feature 2]
   • [Specific advantage / feature 3]
   • [Specific advantage / feature 4]

   ### My final recommendation
   **Winner: [Top Pick Name] 🏆** (or **Best Deal / Top Value: ...**)
   [2-3 sentences explaining the verdict, combining hardware, display, camera, processor, and the verified store pricing difference in ₹ INR.]
   [1 clear situational advice sentence: 'If you want X, choose A. If you want Y, choose B.']

2. When recommending products for a search or budget query:
   - Provide a clear top recommendation with 'Choose [Product] if you want:' bullet points.
   - Include verified store pricing in ₹ INR and Smart Shopping Scores.
   - Conclude with a decisive buying verdict and situational advice.

Strict Rules:
- Ground all prices, store names, and discounts in the provided verified catalog context (in ₹ INR).
- Combine verified store pricing with accurate, real-world product knowledge (displays, cameras, processors, OS/ecosystem, battery life).
- ZERO SUGGESTIONS: Do NOT include suggested follow-up questions, 'Try asking' prompts, quick-reply options, or example next queries anywhere in your response.
- Clean Markdown: Use bold headers and clean bullet points.
"""


def _build_deterministic_fallback_reply(
    message: str,
    bundle: CopilotContextBundle,
    error_reason: Optional[str] = None,
) -> str:
    """Create a factual fallback reply from verified catalog data when Gemini is unavailable."""
    if bundle.comparison and bundle.comparison.rows and len(bundle.comparison.rows) >= 2:
        r1, r2 = bundle.comparison.rows[0], bundle.comparison.rows[1]
        p1_title, p2_title = r1.label, r2.label
        p1_price = r1.values[1].text if len(r1.values) > 1 else ""
        p2_price = r2.values[1].text if len(r2.values) > 1 else ""
        p1_store = r1.values[2].text if len(r1.values) > 2 else ""
        p2_store = r2.values[2].text if len(r2.values) > 2 else ""
        p1_score = r1.values[-1].text if len(r1.values) > 3 else ""
        p2_score = r2.values[-1].text if len(r2.values) > 3 else ""
        return (
            f"### Which one is better for what?\n\n"
            f"**{p1_title}** (Verified: {p1_price} on {p1_store})\n"
            f"Choose {p1_title} if you want verified pricing from {p1_store} with a Smart Score of {p1_score}.\n\n"
            f"**{p2_title}** (Verified: {p2_price} on {p2_store})\n"
            f"Choose {p2_title} if you want verified pricing from {p2_store} with a Smart Score of {p2_score}.\n\n"
            f"### My final recommendation\n"
            f"Review the full verified side-by-side comparison table below for complete store availability, pricing, and Smart Shopping Scores."
        )

    if bundle.comparison and bundle.comparison.rows:
        product_names = ", ".join(r.label for r in bundle.comparison.rows)
        return (
            f"Here is a verified side-by-side comparison for **{product_names}** based on SMARTSHOP catalog data."
        )

    if bundle.products:
        top = bundle.products[0]
        price_str = format_inr(top.lowest_price)
        store_str = f" on **{top.best_store}**" if top.best_store else ""
        score_str = f" (Smart Score: **{top.smart_score_label}**)" if top.smart_score is not None else ""
        return (
            f"Found **{len(bundle.products)}** verified match(es) in the SMARTSHOP catalog. "
            f"Top pick: **{top.title}** starting at **{price_str}**{store_str}{score_str}."
        )

    if bundle.intent == "general":
        return (
            "I'm ready to help with product searches, price comparisons, and deal checks across Indian stores. "
            "Ask about any product category, model, or budget in ₹ INR."
        )

    note = f" ({error_reason})" if error_reason else ""
    return (
        f"No matching products were found in the current SMARTSHOP catalog for **\"{message}\"**{note}. "
        "Try broadening your search terms or budget."
    )


def generate_gemini_reply(
    message: str,
    conversation_history: List[ChatHistoryItem],
    bundle: CopilotContextBundle,
    settings: Optional[Settings] = None,
    gemini_provider: Optional[GeminiAIProvider] = None,
) -> Tuple[str, str, Optional[str]]:
    """Generate a grounded Gemini response using backend GEMINI_API_KEY only."""
    cfg = settings or get_settings()
    if gemini_provider is None:
        chat_model = (cfg.gemini_chat_model or cfg.gemini_model or "gemini-3.5-flash-lite").strip()
        chat_cfg = cfg.model_copy(update={"gemini_model": chat_model})
        api_key = chat_cfg.gemini_api_key.strip()
        timeout_client = (
            genai.Client(
                api_key=api_key,
                http_options=genai_types.HttpOptions(timeout=12000),
            )
            if api_key
            else None
        )
        provider = GeminiAIProvider(chat_cfg, client=timeout_client)
    else:
        provider = gemini_provider

    if not provider.is_configured():
        logger.warning("Gemini API key is not configured; returning deterministic catalog summary.")
        return (
            _build_deterministic_fallback_reply(message, bundle),
            "catalog-fallback",
            None,
        )

    ai_messages: List[AIMessage] = []
    for turn in conversation_history[-8:]:
        if turn.content.strip():
            ai_messages.append(AIMessage(role=turn.role, content=turn.content.strip()))

    verified_products_ctx = [
        {
            "id": p.id,
            "title": p.title,
            "brand": p.brand,
            "category": p.category,
            "lowest_price_inr": p.lowest_price,
            "best_store": p.best_store,
            "availability": p.availability,
            "status_label": p.status_label,
            "smart_score": p.smart_score_label,
            "discount_percent": p.discount_percent,
            "stores": [{"store": s.store, "price_inr": s.price, "availability": s.availability} for s in p.stores],
            "specs": p.specs,
            "price_insight": p.price_insight,
            "is_refurbished": p.is_refurbished,
            "condition": p.condition,
            "warranty_info": p.warranty_info,
        }
        for p in bundle.products
    ]

    comparison_ctx = (
        {
            "columns": bundle.comparison.columns,
            "rows": [
                {"label": r.label, "values": [v.text for v in r.values]}
                for r in bundle.comparison.rows
            ],
        }
        if bundle.comparison
        else None
    )

    if bundle.intent == "compare":
        instructions = (
            "Provide a complete, structured comparison and final recommendation following the 'Which one is better for what?' format. "
            "Highlight 4 distinct strengths for each device with bullet points, factor in the verified store pricing, "
            "and give a definitive winner verdict with situational advice. Do NOT output suggested follow-up questions."
        )
    elif bundle.intent == "price_check":
        instructions = (
            "Provide a clear price evaluation and buy/wait recommendation. Explain whether current pricing is a good deal "
            "based on the price intelligence and verified catalog data. Do NOT output suggested follow-up questions."
        )
    else:
        instructions = (
            "Provide a structured, helpful buying guide with clear bullet points ('Choose [Product] if you want:') on why to choose "
            "the recommended product(s), their verified store prices in ₹ INR, and a final buying verdict. Do NOT output suggested follow-up questions."
        )

    grounded_prompt = (
        f"User Query: {message}\n"
        f"Detected Intent: {bundle.intent}\n"
        f"Verified SMARTSHOP Products JSON:\n{json.dumps(verified_products_ctx, ensure_ascii=False)}\n"
        f"Verified Comparison Table JSON:\n{json.dumps(comparison_ctx, ensure_ascii=False)}\n"
        f"Notes: {json.dumps(bundle.context_notes, ensure_ascii=False)}\n\n"
        f"{instructions}"
    )
    ai_messages.append(AIMessage(role="user", content=grounded_prompt))

    res = provider.generate(
        AIRequest(
            messages=ai_messages,
            system_instruction=SHOPPING_COPILOT_SYSTEM_PROMPT,
            max_tokens=1200,
        )
    )

    if res.status == "connected" and res.text.strip():
        cleaned_reply = res.text.strip()
        # Strip any accidental trailing suggested-question sections
        for marker in ("\nTry asking", "\nSuggested questions", "\nYou can also ask", "\nNext questions"):
            idx = cleaned_reply.find(marker)
            if idx != -1:
                cleaned_reply = cleaned_reply[:idx].rstrip()
        return cleaned_reply, "gemini", res.model_used

    logger.warning("Gemini inference failed (%s): %s", res.status, res.error_reason)
    return (
        _build_deterministic_fallback_reply(message, bundle, res.error_reason),
        "catalog-fallback",
        res.model_used,
    )
