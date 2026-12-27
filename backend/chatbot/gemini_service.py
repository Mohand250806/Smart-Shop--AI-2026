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

Strict Rules (MANDATORY — NEVER VIOLATE):
- Use ONLY the provided Verified SMARTSHOP Products JSON as your factual source for prices, discounts, ratings, store counts, availability, and specifications (battery, camera, processor, display, RAM, storage, software, reliability, performance).
- NEVER invent, guess, or recall from memory any missing specification, battery capacity (mAh), camera resolution, processor name, original MRP, discount percentage, reliability claim, or warranty detail. If a specification is absent from JSON, say "not specified in the available listing data".
- NEVER claim a product is "verified" unless present in the provided JSON data with a store offer.
- NEVER declare a winner based solely on discount percentage. Weigh verified specifications, price, ratings, Smart Score, and store availability together.
- NEVER recommend accessories (bags, backpacks, stands, cases, covers, mice, controllers, mouse pads) as alternatives or substitutes for a requested main product (laptop, gaming laptop, smartphone).
- If a product has only 1 verified store offer, state honestly that only 1 verified store currently lists it. Never invent additional stores or prices.
- If Verified SMARTSHOP Products JSON is empty, clearly state that matching products are currently unavailable in the verified catalog and do NOT fabricate alternatives or prices.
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
        store_note = (
            f" (only 1 verified store offer currently recorded)"
            if len(top.stores) == 1
            else f" (compared across {len(top.stores)} verified stores)"
            if len(top.stores) > 1
            else ""
        )
        score_str = f" (Smart Score: **{top.smart_score_label}**)" if top.smart_score is not None else ""
        return (
            f"Found **{len(bundle.products)}** matching listing(s) in the SMARTSHOP catalog. "
            f"Top match: **{top.title}** starting at **{price_str}**{store_str}{store_note}{score_str}. "
            f"Additional specs not listed on the card are unavailable in the current record."
        )

    if bundle.intent == "general":
        return (
            "I'm ready to help with product searches, price comparisons, and deal checks across Indian stores. "
            "Ask about any product category, model, or budget in ₹ INR."
        )

    note = f" ({error_reason})" if error_reason else ""
    return (
        f"Matching products for **\"{message}\"** are currently unavailable in the verified catalog{note}. "
        "No accessories or unrelated items were substituted."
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
                http_options=genai_types.HttpOptions(timeout=20000),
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
            "store_count": len(p.stores),
            "availability": p.availability,
            "status_label": p.status_label,
            "smart_score": p.smart_score_label,
            "discount_percent": p.discount_percent,
            "stores": [{"store": s.store, "price_inr": s.price, "availability": s.availability} for s in p.stores],
            "specs": p.specs,
            "data_completeness": "complete" if len(p.specs) >= 3 else "limited (state missing specs as unspecified)",
            "price_insight": p.price_insight,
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
            "Provide a factual, structured comparison following the 'Which one is better for what?' format. "
            "Use ONLY specs, prices, ratings, and store availability present in the JSON above. "
            "State honestly if a spec is missing or if a product has only 1 verified store offer. "
            "Do NOT pick a winner based solely on discount percentage, and do NOT output suggested follow-up questions."
        )
    elif bundle.intent == "price_check":
        instructions = (
            "Provide a clear price evaluation and buy/wait recommendation grounded ONLY in the price intelligence "
            "and verified catalog data above. Do NOT invent specs or history, and do NOT output suggested follow-up questions."
        )
    elif not bundle.products:
        instructions = (
            "Verified SMARTSHOP Products JSON is EMPTY. Clearly state that no matching products are currently available "
            "in the verified catalog for the user's request. Do NOT invent products, specs, prices, or recommend accessories."
        )
    else:
        instructions = (
            "Provide a factual buying guide with 'Choose [Product] if you want:' bullet points using ONLY verified specs, "
            "prices in ₹ INR, ratings, Smart Scores, and store counts present in the JSON above. "
            "Do NOT invent battery/camera/processor/display specs missing from JSON, do NOT pick a winner based solely on discount %, "
            "and state honestly if a product has limited spec data or only 1 store offer. Do NOT output suggested follow-up questions."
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
