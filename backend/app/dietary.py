"""Canonical restriction metadata and deterministic recipe filtering."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

DIETARY_OPTIONS: tuple[dict[str, str], ...] = (
    {"condition_id": "high_bp", "name_en": "High Blood Pressure (Low Salt & Oil)", "name_ur": "High BP ke Mareez"},
    {"condition_id": "low_bp", "name_en": "Low Blood Pressure (Steady Energy & Hydration)", "name_ur": "Low BP ke Mareez"},
    {"condition_id": "diabetic_friendly", "name_en": "Diabetic-Friendly", "name_ur": "Sugar ke Mareez"},
    {"condition_id": "no_eggs", "name_en": "Egg Allergy / No Eggs", "name_ur": "Anday se Parhez"},
    {"condition_id": "no_dairy", "name_en": "Dairy / Lactose-Free", "name_ur": "Doodh aur Dahi se Parhez"},
    {"condition_id": "gluten_free", "name_en": "Gluten / Wheat-Free", "name_ur": "Gandum / Aata se Parhez"},
    {"condition_id": "low_uric_acid", "name_en": "Low Uric Acid / Gout-Friendly", "name_ur": "Uric Acid se Parhez"},
    {"condition_id": "vegetarian", "name_en": "Vegetarian (No Chicken/Meat)", "name_ur": "Sabzi Khor (Chicken/Gosht Nahi)"},
    {"condition_id": "low_spice_gerd", "name_en": "Mild Spice / Acidity-Friendly", "name_ur": "Kam Mirch / Maiday ki Tezabiyat"},
)

DIETARY_CONDITION_IDS = tuple(option["condition_id"] for option in DIETARY_OPTIONS)

RECIPE_EXCLUSIONS: dict[str, frozenset[str]] = {
    "high_bp": frozenset({"chicken_karahi", "chicken_nihari"}),
    "low_bp": frozenset(),
    "diabetic_friendly": frozenset({"chicken_pulao"}),
    "no_eggs": frozenset({"aloo_anday", "anda_chana"}),
    "no_dairy": frozenset({"kadhi_pakora", "chicken_qorma", "chicken_handi", "chicken_pulao", "aloo_chicken"}),
    "gluten_free": frozenset({"chicken_nihari"}),
    "low_uric_acid": frozenset({"daal_mash", "aloo_palak", "white_chanay", "anda_chana"}),
    "vegetarian": frozenset({"chicken_pulao", "aloo_chicken", "chicken_karahi", "chicken_qorma", "chicken_handi", "chicken_nihari"}),
    "low_spice_gerd": frozenset({"chicken_karahi", "chicken_nihari", "white_chanay"}),
}

PRIORITY_RECIPE_IDS: dict[str, tuple[str, ...]] = {
    "high_bp": ("aloo_palak", "daal_channa", "daal_masoor", "aloo_mutter"),
    "low_bp": ("anda_chana", "aloo_anday", "aloo_chicken", "kadhi_pakora", "daal_channa"),
    "diabetic_friendly": ("daal_channa", "daal_masoor", "aloo_palak", "aloo_chicken"),
}

SAFE_FALLBACK_RECIPE_IDS = frozenset({"daal_channa", "daal_masoor", "aloo_mutter"})


def normalize_dietary_conditions(conditions: Iterable[str] | None) -> list[str]:
    """Deduplicate conditions in canonical order; high BP wins a BP conflict."""
    selected = set(conditions or ())
    if "high_bp" in selected:
        selected.discard("low_bp")
    return [condition_id for condition_id in DIETARY_CONDITION_IDS if condition_id in selected]


def excluded_recipe_ids(conditions: Iterable[str] | None) -> set[str]:
    selected = normalize_dietary_conditions(conditions)
    return set().union(*(RECIPE_EXCLUSIONS[condition_id] for condition_id in selected))


def allowed_recipe_catalog(
    recipes: dict[str, dict[str, Any]], conditions: Iterable[str] | None,
) -> dict[str, dict[str, Any]]:
    """Return only recipes safe under the selected deterministic exclusion table."""
    blocked = excluded_recipe_ids(conditions)
    allowed = {recipe_id: row for recipe_id, row in recipes.items() if recipe_id not in blocked}
    if not SAFE_FALLBACK_RECIPE_IDS.issubset(allowed):
        raise RuntimeError("Dietary rules must preserve all three safe fallback recipes")
    return allowed


def priority_recipe_ids(conditions: Iterable[str] | None) -> list[str]:
    prioritized: list[str] = []
    for condition_id in normalize_dietary_conditions(conditions):
        for recipe_id in PRIORITY_RECIPE_IDS.get(condition_id, ()):
            if recipe_id not in prioritized:
                prioritized.append(recipe_id)
    return prioritized
