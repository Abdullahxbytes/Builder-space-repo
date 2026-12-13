"""Small, bounded Groq JSON-mode client for planning and conditional advice."""

from __future__ import annotations

import json
import logging
import re
import unicodedata
from typing import Any

import httpx

from app.config import Settings
from app.dietary import normalize_dietary_conditions
from app.fallback_service import repair_schedule

logger = logging.getLogger(__name__)
DEFAULT_TIP_EN = (
    "The current basket is over budget. Try replacing one higher-cost dish "
    "with a lentil or vegetable meal."
)
DEFAULT_TIP_UR = (
    "Maujooda rashan budget se zyada hai. Kisi mehngay khanay ki jagah "
    "daal ya sabzi ka khana azmaein."
)

CONDITION_KEYWORDS: dict[str, tuple[str, ...]] = {
    "high_bp": ("high bp", "bp high", "high blood pressure", "blood pressure zyada", "namak kam"),
    "low_bp": ("low bp", "bp low", "low blood pressure", "blood pressure kam", "chakkar aate hain"),
    "diabetic_friendly": ("diabetic", "diabetes", "sugar"),
    "no_eggs": ("anday se allergy", "anda se allergy", "egg allergy", "no eggs", "anday se parhez"),
    "no_dairy": ("doodh dahi", "dairy", "lactose", "no dairy", "doodh se allergy"),
    "gluten_free": ("gandum", "aata se parhez", "gluten", "wheat free"),
    "low_uric_acid": ("uric acid", "gout"),
    "vegetarian": ("chicken nahi", "chicken nahin", "murgh nahi", "murgh nahin", "gosht nahi", "gosht nahin", "vegetarian", "sabzi khor"),
    "low_spice_gerd": ("tezabiyat", "kam mirch", "low spice", "gerd", "acidity"),
}


def parse_dietary_conditions(text: str) -> list[str]:
    """Offline Roman Urdu/English condition parsing, applied before Groq."""
    normalized = unicodedata.normalize("NFKC", text.casefold())
    normalized = re.sub(r"[^\w\s]", " ", normalized)
    padded = f" {re.sub(r'\s+', ' ', normalized).strip()} "
    found = [
        condition_id for condition_id, phrases in CONDITION_KEYWORDS.items()
        if any(f" {phrase} " in padded for phrase in phrases)
    ]
    return normalize_dietary_conditions(found)


async def _completion(
    *, settings: Settings, system_prompt: str, user_payload: dict[str, Any],
) -> dict[str, Any] | None:
    if not settings.groq_api_key:
        return None
    headers = {"Authorization": f"Bearer {settings.groq_api_key}", "Content-Type": "application/json"}
    models = [settings.groq_primary_model, settings.groq_retry_model]
    try:
        async with httpx.AsyncClient(timeout=settings.groq_timeout_seconds) as client:
            for index, model in enumerate(models):
                try:
                    response = await client.post(
                        f"{settings.groq_base_url}/chat/completions",
                        headers=headers,
                        json={
                            "model": model,
                            "temperature": 0.25,
                            "response_format": {"type": "json_object"},
                            "messages": [
                                {"role": "system", "content": system_prompt},
                                {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
                            ],
                        },
                    )
                except httpx.HTTPError as exc:
                    logger.info("Groq request failed (%s)", type(exc).__name__)
                    return None
                if response.status_code == 429 and index == 0:
                    continue
                if response.is_error:
                    logger.info("Groq returned HTTP %s", response.status_code)
                    return None
                try:
                    content = response.json()["choices"][0]["message"]["content"]
                    parsed = json.loads(content)
                except (ValueError, KeyError, IndexError, TypeError):
                    logger.info("Groq response did not contain valid JSON output")
                    return None
                return parsed if isinstance(parsed, dict) else None
    except (httpx.HTTPError, TimeoutError, ValueError) as exc:
        logger.info("Groq client failed (%s)", type(exc).__name__)
    return None


async def curate_plan(
    *, settings: Settings, request: dict[str, Any], catalogs: dict[str, Any],
) -> dict[str, Any] | None:
    """Ask Groq for meal choices and pantry parsing; repair all returned IDs."""
    recipe_catalog = [
        {"recipe_id": row["recipe_id"], "name_en": row["name_en"], "name_ur": row["name_ur"], "tier": row["tier"]}
        for row in catalogs["recipe_list"]
    ]
    required_slots = ["breakfast", "lunch", "dinner"] if request["meals_per_day"] == 3 else ["lunch", "dinner"]
    response = await _completion(
        settings=settings,
        system_prompt=(
            "You are RationSmart's Pakistani home-meal curator. Return one JSON object only with keys "
            "schedule, parsed_excluded_sku_ids, summary_en, summary_ur. Use only recipe IDs in the supplied "
            "catalog for lunch and dinner. For breakfast, use recipe_id breakfast_staples. Include every day "
            "and every requested slot exactly once. Choose varied, practical dishes that fit the budget tier "
            "and stated preferences. dietary_conditions were detected deterministically and the supplied "
            "recipe catalog is already filtered. Never select outside it. High BP and low BP are distinct "
            "conditions; never infer one from the other. Prefer priority_recipe_ids when choosing. "
            "Parse pantry text only to known SKU IDs. Never calculate quantities, "
            "prices, store rankings, or savings. Write Roman Urdu in Latin letters."
        ),
        user_payload={
            "budget_pkr": request["budget_pkr"],
            "days": request["days"],
            "headcount": request["headcount"],
            "meals_per_day": request["meals_per_day"],
            "required_slots": required_slots,
            "dietary_conditions": request.get("dietary_conditions", []),
            "priority_recipe_ids": request.get("priority_recipe_ids", []),
            "preferences_text": request.get("preferences_text", ""),
            "pantry_text": request.get("pantry_text", request.get("already_at_home_text", "")),
            "known_sku_ids": sorted(catalogs["skus"]),
            "recipe_catalog": recipe_catalog,
        },
    )
    if response is None:
        return None

    schedule, repaired = repair_schedule(
        response.get("schedule"), days=request["days"], meals_per_day=request["meals_per_day"],
        headcount=request["headcount"], budget_pkr=request["budget_pkr"],
        recipes=catalogs["recipes"], preferences_text=request.get("preferences_text", ""),
        dietary_conditions=request.get("dietary_conditions", []),
    )
    parsed_ids = response.get("parsed_excluded_sku_ids", [])
    if not isinstance(parsed_ids, list):
        parsed_ids = []
    parsed_ids = sorted({sku_id for sku_id in parsed_ids if isinstance(sku_id, str) and sku_id in catalogs["skus"]})
    return {
        "schedule": schedule,
        "parsed_excluded_sku_ids": parsed_ids,
        "summary": {"summary_en": response.get("summary_en"), "summary_ur": response.get("summary_ur")},
        "ai_used": True,
        "schedule_repaired": repaired,
    }


async def advise_bachat(
    *, settings: Settings, budget_pkr: int, schedule: list[dict[str, Any]],
    cheapest_store: dict[str, Any], recipes: dict[str, dict[str, Any]],
    dietary_conditions: list[str] | tuple[str, ...] = (),
) -> dict[str, Any] | None:
    """Ask for a single dish-swap proposal after deterministic pricing is over budget."""
    response = await _completion(
        settings=settings,
        system_prompt=(
            "You are RationSmart's bilingual budget coach. Return JSON only with keys tip_en, tip_ur, and "
            "suggested_swap. The swap is null or an object with day, slot, remove_recipe_id, add_recipe_id. "
            "Choose a real lower-cost recipe from the supplied catalog and an existing lunch/dinner slot. "
            "That catalog is already filtered for dietary conditions; only use its recipe IDs. "
            "Do not estimate or invent savings; deterministic code will calculate them. Keep each tip to two "
            "short sentences. Write Roman Urdu in Latin letters."
        ),
        user_payload={
            "budget_pkr": budget_pkr,
            "cheapest_store_id": cheapest_store["store_id"],
            "total_cost_pkr": cheapest_store["total_cost_pkr"],
            "dietary_conditions": normalize_dietary_conditions(dietary_conditions),
            "schedule": schedule,
            "recipe_catalog": [
                {"recipe_id": row["recipe_id"], "name_en": row["name_en"], "tier": row["tier"]}
                for row in recipes.values()
            ],
        },
    )
    if response is None:
        return None
    swap = response.get("suggested_swap")
    if not isinstance(swap, dict):
        swap = None
    tip_en = response.get("tip_en")
    tip_ur = response.get("tip_ur")
    return {
        "tip_en": tip_en if isinstance(tip_en, str) else DEFAULT_TIP_EN,
        "tip_ur": tip_ur if isinstance(tip_ur, str) else DEFAULT_TIP_UR,
        "suggested_swap": swap,
    }
