"""Pure deterministic recipe scaling, retail pack selection, and store ranking."""

from __future__ import annotations

from math import ceil
from typing import Any

from app.dietary import normalize_dietary_conditions

TOLERANCE = 1.15
BREAKFAST_PER_PERSON_DAY = {
    "eggs": 1,
    "atta_wheat": 90,
    "tea_leaves": 4,
    "milk_pack": 80,
    "sugar": 10,
    "cooking_oil": 10,
}


def _choice_cost(choice: dict[int, int], pack_options: list[dict[str, Any]]) -> int:
    return sum(pack_options[index]["price_pkr"] * count for index, count in choice.items())


def select_optimal_packs(required_qty: float, pack_options: list[dict[str, Any]]) -> dict[str, Any]:
    """Choose the closest retail pack capacity, allowing a shortage up to 15%.

    Capacity just below demand is selected when demand is no more than 1.15x
    that capacity. Otherwise the smallest capacity that covers demand wins.
    Combinations of pack sizes are considered, with lowest cost breaking ties.
    """
    if required_qty <= 0:
        return {"selected_qty": 0, "packs": [], "line_total_pkr": 0, "tolerance_applied": False}
    if not pack_options:
        raise ValueError("At least one pack option is required")

    options = sorted(pack_options, key=lambda item: (item["pack_size"], item["price_pkr"], item["label"]))
    target = int(ceil(required_qty))
    largest_size = options[-1]["pack_size"]
    capacity_limit = target + largest_size
    small_options = options[:-1]
    lower: tuple[int, int, dict[int, int]] | None = None
    upper: tuple[int, int, dict[int, int]] | None = None

    def consider(choice: dict[int, int], total_size: int) -> None:
        nonlocal lower, upper
        if total_size <= 0 or total_size > capacity_limit:
            return
        cost = _choice_cost(choice, options)
        candidate = (total_size, cost, choice.copy())
        if total_size < target:
            if lower is None or total_size > lower[0] or (total_size == lower[0] and cost < lower[1]):
                lower = candidate
        elif upper is None or total_size < upper[0] or (total_size == upper[0] and cost < upper[1]):
            upper = candidate

    def enumerate_smaller(index: int, total_size: int, choice: dict[int, int]) -> None:
        if index == len(small_options):
            if total_size > capacity_limit:
                return
            remaining = target - total_size
            floor_count = max(0, remaining // largest_size)
            for large_count in {floor_count, floor_count + 1}:
                candidate_size = total_size + large_count * largest_size
                candidate_choice = choice.copy()
                if large_count:
                    candidate_choice[len(options) - 1] = large_count
                consider(candidate_choice, candidate_size)
            return

        pack = small_options[index]
        max_count = (capacity_limit - total_size) // pack["pack_size"]
        for count in range(max_count + 1):
            if count:
                choice[index] = count
            else:
                choice.pop(index, None)
            enumerate_smaller(index + 1, total_size + count * pack["pack_size"], choice)
        choice.pop(index, None)

    enumerate_smaller(0, 0, {})
    if lower is not None and required_qty <= lower[0] * TOLERANCE + 1e-9:
        selected = lower
        tolerance_applied = True
    else:
        if upper is None:
            raise ValueError("Pack catalog cannot cover the requested quantity")
        selected = upper
        tolerance_applied = False

    pack_lines = []
    for index, count in sorted(selected[2].items()):
        option = options[index]
        pack_lines.append({
            "label": option["label"],
            "pack_size": option["pack_size"],
            "packs_count": count,
            "price_pkr": option["price_pkr"],
            "line_total_pkr": option["price_pkr"] * count,
            "price_source": option.get("price_source", "store_estimate"),
        })
    return {
        "selected_qty": selected[0],
        "packs": pack_lines,
        "line_total_pkr": selected[1],
        "tolerance_applied": tolerance_applied,
    }


def aggregate_requirements(
    *, schedule: list[dict[str, Any]], headcount: int, meals_per_day: int,
    recipes: dict[str, dict[str, Any]], dietary_conditions: list[str] | tuple[str, ...] | set[str] = (),
) -> dict[str, float]:
    active = set(normalize_dietary_conditions(dietary_conditions))
    required: dict[str, float] = {}
    for day in schedule:
        for meal in day["meals"]:
            recipe_id = meal["recipe_id"]
            if recipe_id == "breakfast_staples":
                continue
            recipe = recipes.get(recipe_id)
            if recipe is None:
                raise ValueError(f"Unknown recipe_id {recipe_id!r}")
            for ingredient in recipe["ingredients"]:
                sku_id = ingredient["sku_id"]
                if "no_eggs" in active and sku_id == "eggs":
                    continue
                if "no_dairy" in active and sku_id in {"yogurt", "milk_pack"}:
                    continue
                required[sku_id] = required.get(sku_id, 0) + ingredient["quantity_per_serving"] * headcount

    if meals_per_day == 3:
        for sku_id, amount_per_person_day in BREAKFAST_PER_PERSON_DAY.items():
            if "no_eggs" in active and sku_id == "eggs":
                continue
            if "diabetic_friendly" in active and sku_id == "sugar":
                continue
            if "no_dairy" in active and sku_id in {"yogurt", "milk_pack"}:
                continue
            required[sku_id] = required.get(sku_id, 0) + amount_per_person_day * headcount * len(schedule)

    if "low_bp" in active and "no_dairy" not in active:
        required["yogurt"] = required.get("yogurt", 0) + 100 * headcount * len(schedule)

    if "no_dairy" in active:
        required.pop("yogurt", None)
        required.pop("milk_pack", None)

    if "gluten_free" in active:
        wheat_quantity = required.pop("atta_wheat", 0)
        if wheat_quantity:
            required["basmati_rice"] = required.get("basmati_rice", 0) + wheat_quantity * (100 / 120)

    if "high_bp" in active:
        for sku_id, factor in (("salt", 0.5), ("cooking_oil", 0.75)):
            if sku_id in required:
                required[sku_id] *= factor

    if "low_spice_gerd" in active:
        for sku_id in ("red_chili", "garam_masala"):
            if sku_id in required:
                required[sku_id] *= 0.5
    return required


def _price_store(
    *, store: dict[str, Any], requirements: dict[str, float], excluded_sku_ids: set[str],
    skus: dict[str, dict[str, Any]], zone_id: str, budget_pkr: int,
) -> dict[str, Any]:
    shopping_items = []
    subtotal = 0
    for sku_id in sorted(requirements):
        if sku_id in excluded_sku_ids or requirements[sku_id] <= 0:
            continue
        sku = skus[sku_id]
        selection = select_optimal_packs(requirements[sku_id], store["products"][sku_id]["packs"])
        if not selection["packs"]:
            continue
        subtotal += selection["line_total_pkr"]
        pack_label = " + ".join(f"{pack['label']} x{pack['packs_count']}" for pack in selection["packs"])
        shopping_items.append({
            "sku_id": sku_id,
            "name_en": sku["name_en"],
            "name_ur": sku["name_ur"],
            "required_qty": round(requirements[sku_id], 2),
            "unit": sku["unit"],
            "selected_qty": selection["selected_qty"],
            "pack_label": pack_label,
            "packs": selection["packs"],
            "line_total_pkr": selection["line_total_pkr"],
            "tolerance_applied": selection["tolerance_applied"],
            "price_source": ", ".join(dict.fromkeys(
                pack["price_source"] for pack in selection["packs"]
            )),
        })

    delivery_fee = store["zone_fees"][zone_id]
    if subtotal >= store["free_delivery_threshold_pkr"]:
        delivery_fee = 0
    total = subtotal + delivery_fee
    return {
        "store_id": store["store_id"],
        "name_en": store["name_en"],
        "name_ur": store["name_ur"],
        "store_url": store["store_url"],
        "estimated_delivery_mins": store["estimated_delivery_mins"],
        "delivery_available": store.get("delivery_available", True),
        "purchaseable": store.get("purchaseable", True),
        "availability_notice": store.get("availability_notice"),
        "items_subtotal_pkr": subtotal,
        "delivery_fee_pkr": delivery_fee,
        "total_cost_pkr": total,
        "budget_delta_pkr": budget_pkr - total,
        "items": shopping_items,
    }


def quote_all_stores(
    *, schedule: list[dict[str, Any]], budget_pkr: int, headcount: int,
    meals_per_day: int, zone_id: str, excluded_sku_ids: set[str],
    catalogs: dict[str, Any], dietary_conditions: list[str] | tuple[str, ...] | set[str] = (),
) -> list[dict[str, Any]]:
    requirements = aggregate_requirements(
        schedule=schedule, headcount=headcount, meals_per_day=meals_per_day,
        recipes=catalogs["recipes"], dietary_conditions=dietary_conditions,
    )
    quotes = [
        _price_store(
            store=store, requirements=requirements, excluded_sku_ids=excluded_sku_ids,
            skus=catalogs["skus"], zone_id=zone_id, budget_pkr=budget_pkr,
        )
        for store in catalogs["store_list"] if store.get("purchaseable", True)
    ]
    quotes.sort(key=lambda row: (row["total_cost_pkr"], row["estimated_delivery_mins"]))
    for rank, quote in enumerate(quotes, start=1):
        quote["rank"] = rank
    return quotes


def quote_one_store(
    *, store_id: str, schedule: list[dict[str, Any]], budget_pkr: int, headcount: int,
    meals_per_day: int, zone_id: str, excluded_sku_ids: set[str], catalogs: dict[str, Any],
    dietary_conditions: list[str] | tuple[str, ...] | set[str] = (),
) -> dict[str, Any]:
    requirements = aggregate_requirements(
        schedule=schedule, headcount=headcount, meals_per_day=meals_per_day,
        recipes=catalogs["recipes"], dietary_conditions=dietary_conditions,
    )
    store = catalogs["stores"][store_id]
    return _price_store(
        store=store, requirements=requirements, excluded_sku_ids=excluded_sku_ids,
        skus=catalogs["skus"], zone_id=zone_id, budget_pkr=budget_pkr,
    )


def price_plan(**kwargs: Any) -> dict[str, Any]:
    """Compatibility wrapper returning ranked quotes and ingredient requirements."""
    requirements = aggregate_requirements(
        schedule=kwargs["schedule"], headcount=kwargs["headcount"],
        meals_per_day=kwargs["meals_per_day"], recipes=kwargs["catalogs"]["recipes"],
    )
    return {
        "stores_ranked": quote_all_stores(**kwargs),
        "required_quantities": requirements,
    }
