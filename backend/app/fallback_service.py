"""Deterministic meal planning, schedule repair, and Roman Urdu pantry matching."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from app.dietary import normalize_dietary_conditions, priority_recipe_ids

BREAKFAST_RECIPE_ID = "breakfast_staples"
SLOT_ORDER_2 = ("lunch", "dinner")
SLOT_ORDER_3 = ("breakfast", "lunch", "dinner")

PANTRY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "atta_wheat": ("atta", "aata", "wheat flour", "flour", "gehun ka atta"),
    "cooking_oil": ("cooking oil", "oil", "tel", "tail", "banaspati oil"),
    "eggs": ("egg", "eggs", "anda", "anday"),
    "ghee": ("ghee", "desi ghee"),
    "milk_pack": ("milk", "doodh"),
    "tea_leaves": ("tea leaves", "chai patti", "tea"),
    "sugar": ("sugar", "cheeni", "chini"),
    "salt": ("salt", "namak"),
    "red_chili": ("red chili", "red chilli", "lal mirch", "mirch powder"),
    "turmeric": ("turmeric", "haldi"),
    "cumin": ("cumin", "zeera", "jeera"),
    "coriander_powder": ("coriander powder", "dhania powder", "dhaniya powder"),
    "garam_masala": ("garam masala",),
    "ginger_garlic": ("ginger garlic", "adrak lehsan", "adrak lahsan", "ginger", "garlic"),
    "green_chili": ("green chili", "green chilli", "hari mirch"),
    "onions": ("onion", "onions", "piyaz", "pyaz"),
    "tomatoes": ("tomato", "tomatoes", "tamatar"),
    "basmati_rice": ("rice", "chawal", "basmati"),
    "potatoes": ("potato", "potatoes", "aloo"),
    "peas": ("peas", "matar"),
    "spinach": ("spinach", "palak"),
    "yogurt": ("yogurt", "dahi"),
    "gram_flour": ("gram flour", "besan"),
    "daal_channa": ("chana daal", "channa daal", "daal channa", "chana dal"),
    "daal_masoor": ("masoor daal", "masoor dal", "daal masoor"),
    "daal_mash": ("mash daal", "maash daal", "daal mash", "urad daal"),
    "moong_daal": ("moong daal", "mung daal", "moong dal"),
    "white_chana": ("white chana", "safed chana", "kabuli chana", "chickpeas"),
    "lemon": ("lemon", "lemon juice", "nimbu"),
    "coriander_leaves": ("fresh coriander", "coriander leaves", "hara dhania", "dhaniya leaves"),
    "whole_spices": ("whole spices", "sabut garam masala", "whole garam masala"),
    "bread": ("bread", "double roti", "sliced bread"),
}


def _normalized(text: str) -> str:
    value = unicodedata.normalize("NFKC", text.casefold())
    value = re.sub(r"[^\w\s]", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def parse_pantry_text(text: str, sku_ids: set[str] | None = None) -> set[str]:
    """Match known English and Roman Urdu item names without asking an LLM."""
    normalized = f" {_normalized(text)} "
    found = set()
    for sku_id, keywords in PANTRY_KEYWORDS.items():
        if sku_ids is not None and sku_id not in sku_ids:
            continue
        for keyword in keywords:
            if f" {_normalized(keyword)} " in normalized:
                found.add(sku_id)
                break
    if any(phrase in normalized for phrase in (" basic masalay ", " basic masala ", "basic spices")):
        found.update({"salt", "red_chili", "turmeric", "cumin", "coriander_powder", "garam_masala"})
    if sku_ids is not None:
        found.intersection_update(sku_ids)
    return found


def _tier_pool(recipes: dict[str, dict[str, Any]], budget_per_person_day: float) -> list[str]:
    tiers = {tier: sorted(recipe_id for recipe_id, row in recipes.items() if row["tier"] == tier)
             for tier in ("economy", "mid", "treat")}
    if budget_per_person_day < 220:
        return tiers["economy"]
    if budget_per_person_day < 400:
        return tiers["economy"] + tiers["economy"] + tiers["mid"] + tiers["treat"][:1]
    return tiers["economy"] + tiers["mid"] + tiers["economy"] + tiers["treat"]


def _preference_order(
    recipe_ids: list[str], preferences_text: str, dietary_conditions: list[str] | tuple[str, ...] = (),
) -> list[str]:
    text = _normalized(preferences_text)
    preferences: list[str] = []
    if any(term in text for term in ("zyada daal", "more lentil", "more daal", "daal zyada")):
        preferences.extend(("daal_masoor", "daal_channa", "daal_mash", "white_chanay"))
    if any(term in text for term in ("pulao", "pilao")):
        preferences.insert(0, "chicken_pulao")
    if "chicken" in text or "murgh" in text:
        preferences.extend(("chicken_pulao", "aloo_chicken", "chicken_karahi", "chicken_qorma"))
    ordered_preferences = priority_recipe_ids(dietary_conditions) + preferences
    preference_rank = {recipe_id: rank for rank, recipe_id in enumerate(dict.fromkeys(ordered_preferences))}
    return sorted(recipe_ids, key=lambda recipe_id: (preference_rank.get(recipe_id, len(preference_rank)), recipe_ids.index(recipe_id)))


def select_fallback_schedule(
    *, days: int, meals_per_day: int, headcount: int, budget_pkr: int,
    recipes: dict[str, dict[str, Any]], preferences_text: str = "",
    dietary_conditions: list[str] | tuple[str, ...] = (),
) -> list[dict[str, Any]]:
    """Build a varied schedule from the curated recipe tiers."""
    slots = SLOT_ORDER_3 if meals_per_day == 3 else SLOT_ORDER_2
    pool = _preference_order(
        _tier_pool(recipes, budget_pkr / max(days * headcount, 1)),
        preferences_text, normalize_dietary_conditions(dietary_conditions),
    )
    schedule: list[dict[str, Any]] = []
    cursor = 0
    previous: list[str] = []
    for day in range(1, days + 1):
        meals = []
        used_today: set[str] = set()
        for slot in slots:
            if slot == "breakfast":
                meals.append({"slot": slot, "recipe_id": BREAKFAST_RECIPE_ID})
                continue
            choice = None
            for offset in range(len(pool)):
                candidate = pool[(cursor + offset) % len(pool)]
                if candidate not in used_today and (candidate not in previous or len(pool) < 3):
                    choice = candidate
                    cursor = (cursor + offset + 1) % len(pool)
                    break
            if choice is None:
                choice = pool[cursor % len(pool)]
                cursor += 1
            meals.append({"slot": slot, "recipe_id": choice})
            used_today.add(choice)
        schedule.append({"day": day, "meals": meals})
        previous = list(used_today)
    return schedule


def repair_schedule(
    raw_schedule: Any,
    *, days: int, meals_per_day: int, headcount: int, budget_pkr: int,
    recipes: dict[str, dict[str, Any]], preferences_text: str = "",
    dietary_conditions: list[str] | tuple[str, ...] = (),
) -> tuple[list[dict[str, Any]], bool]:
    """Keep valid model choices and fill every absent/invalid required slot."""
    fallback = select_fallback_schedule(
        days=days, meals_per_day=meals_per_day, headcount=headcount,
        budget_pkr=budget_pkr, recipes=recipes, preferences_text=preferences_text,
        dietary_conditions=dietary_conditions,
    )
    slots = SLOT_ORDER_3 if meals_per_day == 3 else SLOT_ORDER_2
    fallback_lookup = {day["day"]: {meal["slot"]: meal["recipe_id"] for meal in day["meals"]} for day in fallback}
    incoming: dict[int, dict[str, str]] = {}
    if isinstance(raw_schedule, list):
        for day_row in raw_schedule:
            if not isinstance(day_row, dict):
                continue
            day_num = day_row.get("day")
            if not isinstance(day_num, int) or day_num < 1 or day_num > days:
                continue
            meals = incoming.setdefault(day_num, {})
            day_meals = day_row.get("meals", [])
            if not isinstance(day_meals, list):
                continue
            for meal in day_meals:
                if not isinstance(meal, dict):
                    continue
                slot, recipe_id = meal.get("slot"), meal.get("recipe_id")
                if not isinstance(slot, str) or not isinstance(recipe_id, str):
                    continue
                valid_breakfast = slot == "breakfast" and meals_per_day == 3 and recipe_id == BREAKFAST_RECIPE_ID
                valid_dish = slot in {"lunch", "dinner"} and recipe_id in recipes
                if slot in slots and (valid_breakfast or valid_dish) and slot not in meals:
                    meals[slot] = recipe_id

    repaired = False
    schedule: list[dict[str, Any]] = []
    for day_num in range(1, days + 1):
        meals_out = []
        for slot in slots:
            recipe_id = incoming.get(day_num, {}).get(slot)
            if recipe_id is None:
                recipe_id = fallback_lookup[day_num][slot]
                repaired = True
            meals_out.append({"slot": slot, "recipe_id": recipe_id})
        schedule.append({"day": day_num, "meals": meals_out})
    if not isinstance(raw_schedule, list) or len(raw_schedule) != days:
        repaired = True
    return schedule, repaired


def meal_plan_labels(schedule: list[dict[str, Any]], recipes: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    labelled = []
    for day in schedule:
        meals = []
        for meal in day["meals"]:
            recipe_id = meal["recipe_id"]
            if recipe_id == BREAKFAST_RECIPE_ID:
                name_en, name_ur = "Breakfast staples", "Nashtay ki bunyadi cheezein"
            else:
                recipe = recipes[recipe_id]
                name_en, name_ur = recipe["name_en"], recipe["name_ur"]
            meals.append({"slot": meal["slot"], "recipe_id": recipe_id, "name_en": name_en, "name_ur": name_ur})
        labelled.append({"day": day["day"], "meals": meals})
    return labelled


def default_summaries(ai_summary: dict[str, Any] | None = None) -> tuple[str, str]:
    if ai_summary:
        raw_en = ai_summary.get("summary_en", "")
        raw_ur = ai_summary.get("summary_ur", "")
        summary_en = raw_en.strip() if isinstance(raw_en, str) else ""
        summary_ur = raw_ur.strip() if isinstance(raw_ur, str) else ""
        if summary_en and summary_ur:
            return summary_en, summary_ur
    summary_en = (
        "Your meals are balanced across affordable Pakistani home cooking. "
        "Grocery quantities and store totals are calculated from the curated catalog."
    )
    summary_ur = (
        "Aap ke khanon mein ghar ke Pakistani pakwan aur kifayati options ka tawazun rakha gaya hai. "
        "Rashan ki miqdaar aur store ke kharchay catalog ke mutabiq nikale gaye hain."
    )
    return summary_en, summary_ur
