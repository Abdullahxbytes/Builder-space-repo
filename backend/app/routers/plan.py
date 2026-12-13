"""Health, metadata, planning, and fast recalculation endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request

from app.dietary import (
    DIETARY_OPTIONS,
    allowed_recipe_catalog,
    normalize_dietary_conditions,
    priority_recipe_ids,
)
from app.fallback_service import (
    BREAKFAST_RECIPE_ID,
    default_summaries,
    meal_plan_labels,
    parse_pantry_text,
    repair_schedule,
    select_fallback_schedule,
)
from app.groq_service import advise_bachat, curate_plan, parse_dietary_conditions
from app.local_mix import compute_best_value_mix
from app.location import (
    discover_nearby_stores,
    is_within_islamabad_boundary,
    resolve_zone,
    search_islamabad_locations,
)
from app.pricing_engine import quote_all_stores, quote_one_store
from app.schemas import MetaResponse, PlanRequest, PlanResponse, RecalculateRequest

router = APIRouter()
CATALOG_NOTICE = (
    "Nearby shop costs use USC/PBS reference rates; supermarket prices are estimates. "
    "These are not verified shelf prices or live inventory."
)
DISCLAIMER_EN = (
    "RationSmart is not medical advice. For severe allergies, verify product labels and cross-contact warnings. "
    "Consult your doctor before following a blood-pressure or diabetic diet."
)
DISCLAIMER_UR = (
    "RationSmart tibbi mashwara nahin deta. Shadeed allergy ki surat mein product labels aur cross-contact "
    "warnings zaroor check karein. Blood pressure ya diabetes ki diet apnane se pehle doctor se mashwara karein."
)


def _catalogs(request: Request) -> dict[str, Any]:
    return request.app.state.catalogs


def _catalogs_for_conditions(catalogs: dict[str, Any], conditions: list[str]) -> dict[str, Any]:
    recipes = allowed_recipe_catalog(catalogs["recipes"], conditions)
    return {**catalogs, "recipes": recipes, "recipe_list": list(recipes.values())}


def _plan_summaries(
    conditions: list[str], ai_summary: dict[str, Any] | None = None,
) -> tuple[str, str]:
    if not conditions:
        return default_summaries(ai_summary)
    return (
        "This schedule was filtered using the selected dietary conditions. "
        "Ingredient quantities use deterministic backend rules.",
        "Yeh meal schedule chuni hui dietary conditions ke mutabiq filter kiya gaya hai. "
        "Ingredients ki miqdaar backend ke tay-shuda rules se nikali gayi hai.",
    )


def _validate_exclusions(excluded_ids: list[str], catalogs: dict[str, Any]) -> set[str]:
    unknown = sorted(set(excluded_ids) - set(catalogs["skus"]))
    if unknown:
        raise HTTPException(status_code=422, detail={"message": "Unknown excluded_sku_ids", "sku_ids": unknown})
    return set(excluded_ids)


def _copy_schedule(schedule: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{"day": day["day"], "meals": [dict(meal) for meal in day["meals"]]} for day in schedule]


def _apply_swap(
    schedule: list[dict[str, Any]], swap: Any, recipes: dict[str, dict[str, Any]],
) -> list[dict[str, Any]] | None:
    if not isinstance(swap, dict):
        return None
    day_num = swap.get("day")
    slot = swap.get("slot")
    remove_id = swap.get("remove_recipe_id")
    add_id = swap.get("add_recipe_id")
    if not isinstance(day_num, int) or not isinstance(slot, str) or slot not in {"lunch", "dinner"}:
        return None
    if not isinstance(remove_id, str) or not isinstance(add_id, str) or add_id not in recipes or remove_id == add_id:
        return None
    updated = _copy_schedule(schedule)
    for day in updated:
        if day["day"] != day_num:
            continue
        for meal in day["meals"]:
            if meal["slot"] == slot and meal["recipe_id"] == remove_id:
                meal["recipe_id"] = add_id
                return updated
    return None


def _quote_swap(
    *, schedule: list[dict[str, Any]], candidate: list[dict[str, Any]], store_id: str,
    budget_pkr: int, headcount: int, meals_per_day: int, zone_id: str,
    excluded_sku_ids: set[str], catalogs: dict[str, Any], dietary_conditions: list[str],
) -> tuple[int, int]:
    before = quote_one_store(
        store_id=store_id, schedule=schedule, budget_pkr=budget_pkr, headcount=headcount,
        meals_per_day=meals_per_day, zone_id=zone_id, excluded_sku_ids=excluded_sku_ids,
        catalogs=catalogs, dietary_conditions=dietary_conditions,
    )["total_cost_pkr"]
    after = quote_one_store(
        store_id=store_id, schedule=candidate, budget_pkr=budget_pkr, headcount=headcount,
        meals_per_day=meals_per_day, zone_id=zone_id, excluded_sku_ids=excluded_sku_ids,
        catalogs=catalogs, dietary_conditions=dietary_conditions,
    )["total_cost_pkr"]
    return before - after, after


def _deterministic_swap(
    *, schedule: list[dict[str, Any]], cheapest_store: dict[str, Any], budget_pkr: int,
    headcount: int, meals_per_day: int, zone_id: str, excluded_sku_ids: set[str],
    catalogs: dict[str, Any], dietary_conditions: list[str],
) -> tuple[dict[str, Any] | None, int]:
    """Find one proven lower-cost meal swap for the currently cheapest store."""
    recipe_ids = catalogs["recipes"]
    economy_ids = sorted(recipe_id for recipe_id, recipe in recipe_ids.items() if recipe["tier"] == "economy")
    meals_to_try = []
    for day in schedule:
        for meal in day["meals"]:
            if meal["slot"] in {"lunch", "dinner"}:
                tier = recipe_ids[meal["recipe_id"]]["tier"]
                meals_to_try.append(({"economy": 0, "mid": 1, "treat": 2}[tier], day["day"], meal))
    meals_to_try.sort(key=lambda row: (-row[0], row[1], row[2]["slot"]))
    best_swap = None
    best_savings = 0
    # Bound the search so this endpoint stays deterministic and quick on the demo path.
    for _, day_num, meal in meals_to_try[:3]:
        for add_id in economy_ids[:4]:
            if add_id == meal["recipe_id"]:
                continue
            proposal = {
                "day": day_num,
                "slot": meal["slot"],
                "remove_recipe_id": meal["recipe_id"],
                "add_recipe_id": add_id,
            }
            candidate = _apply_swap(schedule, proposal, recipe_ids)
            if candidate is None:
                continue
            candidate_total = quote_one_store(
                store_id=cheapest_store["store_id"], schedule=candidate,
                budget_pkr=budget_pkr, headcount=headcount, meals_per_day=meals_per_day,
                zone_id=zone_id, excluded_sku_ids=excluded_sku_ids, catalogs=catalogs,
                dietary_conditions=dietary_conditions,
            )["total_cost_pkr"]
            savings = cheapest_store["total_cost_pkr"] - candidate_total
            if savings > best_savings:
                best_savings = savings
                best_swap = proposal
        if best_swap is not None:
            break
    return best_swap, best_savings


def _advisor(
    *, schedule: list[dict[str, Any]], ranked: list[dict[str, Any]], budget_pkr: int,
    headcount: int, meals_per_day: int, zone_id: str, excluded_sku_ids: set[str],
    catalogs: dict[str, Any], dietary_conditions: list[str], ai_advice: dict[str, Any] | None = None,
) -> dict[str, Any]:
    cheapest = ranked[0]
    if cheapest["total_cost_pkr"] <= budget_pkr:
        return {"triggered": False, "tip_en": "", "tip_ur": "", "suggested_swap": None}

    validated_swap = None
    exact_savings = 0
    if ai_advice:
        candidate = _apply_swap(schedule, ai_advice.get("suggested_swap"), catalogs["recipes"])
        if candidate is not None:
            savings, _ = _quote_swap(
                schedule=schedule, candidate=candidate, store_id=cheapest["store_id"],
                budget_pkr=budget_pkr, headcount=headcount, meals_per_day=meals_per_day,
                zone_id=zone_id, excluded_sku_ids=excluded_sku_ids, catalogs=catalogs,
                dietary_conditions=dietary_conditions,
            )
            if savings > 0:
                raw = ai_advice["suggested_swap"]
                validated_swap = {key: raw[key] for key in ("day", "slot", "remove_recipe_id", "add_recipe_id")}
                exact_savings = savings

    if validated_swap is None:
        validated_swap, exact_savings = _deterministic_swap(
            schedule=schedule, cheapest_store=cheapest, budget_pkr=budget_pkr,
            headcount=headcount, meals_per_day=meals_per_day, zone_id=zone_id,
            excluded_sku_ids=excluded_sku_ids, catalogs=catalogs,
            dietary_conditions=dietary_conditions,
        )

    if validated_swap:
        validated_swap["estimated_savings_pkr"] = exact_savings
        replacement = catalogs["recipes"][validated_swap["add_recipe_id"]]
        if dietary_conditions:
            removed = catalogs["recipes"][validated_swap["remove_recipe_id"]]
            tip_en = (
                f"The lowest-cost basket is over budget. Replace {removed['name_en']} with "
                f"{replacement['name_en']} to save Rs. {exact_savings} at {cheapest['name_en']}."
            )
            tip_ur = (
                f"Sab se sasta basket budget se zyada hai. {removed['name_ur']} ki jagah "
                f"{replacement['name_ur']} rakhne se {cheapest['name_ur']} par Rs. {exact_savings} bachenge."
            )
        else:
            raw_tip_en = ai_advice.get("tip_en") if ai_advice else None
            raw_tip_ur = ai_advice.get("tip_ur") if ai_advice else None
            tip_en = raw_tip_en.strip() if isinstance(raw_tip_en, str) and raw_tip_en.strip() else "The lowest-cost basket is over budget."
            tip_ur = raw_tip_ur.strip() if isinstance(raw_tip_ur, str) and raw_tip_ur.strip() else "Sab se sasta basket budget se zyada hai."
            tip_en = f"{tip_en} Swap in {replacement['name_en']} to save about Rs. {exact_savings} at {cheapest['name_en']}."
            tip_ur = f"{tip_ur} {replacement['name_ur']} shamil karne se {cheapest['name_ur']} par taqreeban Rs. {exact_savings} bach sakte hain."
    else:
        tip_en = (
            ai_advice.get("tip_en") if ai_advice and isinstance(ai_advice.get("tip_en"), str)
            else "The lowest-cost basket is still over budget. Remove a pantry item or choose a shorter plan."
        )
        tip_ur = (
            ai_advice.get("tip_ur") if ai_advice and isinstance(ai_advice.get("tip_ur"), str)
            else "Sab se sasta basket abhi budget se zyada hai. Ghar ki cheezein exclude karein ya din kam karein."
        )
        if not tip_en.strip():
            tip_en = "The lowest-cost basket is still over budget. Remove a pantry item or choose a shorter plan."
        if not tip_ur.strip():
            tip_ur = "Sab se sasta basket abhi budget se zyada hai. Ghar ki cheezein exclude karein ya din kam karein."
        if dietary_conditions:
            tip_en = "The lowest-cost basket is still over budget. Adjust the plan or budget; dietary restrictions were preserved."
            tip_ur = "Sab se sasta basket abhi budget se zyada hai. Plan ya budget badlein; dietary restrictions barqarar rakhi gayi hain."
    return {
        "triggered": True,
        "tip_en": tip_en,
        "tip_ur": tip_ur,
        "suggested_swap": validated_swap,
    }


def _validate_recalculate_schedule(
    schedule: list[dict[str, Any]], *, meals_per_day: int, catalogs: dict[str, Any],
    all_recipe_ids: set[str] | None = None,
) -> list[dict[str, Any]]:
    slots = ["breakfast", "lunch", "dinner"] if meals_per_day == 3 else ["lunch", "dinner"]
    if [day["day"] for day in schedule] != list(range(1, len(schedule) + 1)):
        raise HTTPException(status_code=422, detail="schedule days must be sequential and start at 1")
    normalized = []
    for day in schedule:
        if len(day["meals"]) != len({meal["slot"] for meal in day["meals"]}):
            raise HTTPException(status_code=422, detail=f"day {day['day']} contains duplicate meal slots")
        meals = {meal["slot"]: meal["recipe_id"] for meal in day["meals"]}
        if set(meals) != set(slots):
            raise HTTPException(status_code=422, detail=f"day {day['day']} must contain slots {slots}")
        for slot, recipe_id in meals.items():
            if slot == "breakfast":
                if recipe_id != BREAKFAST_RECIPE_ID:
                    raise HTTPException(status_code=422, detail="breakfast recipe_id must be breakfast_staples")
            elif recipe_id not in catalogs["recipes"]:
                if all_recipe_ids is not None and recipe_id in all_recipe_ids:
                    raise HTTPException(
                        status_code=422,
                        detail=f"recipe_id {recipe_id!r} conflicts with dietary_conditions",
                    )
                raise HTTPException(status_code=422, detail=f"Unknown recipe_id {recipe_id!r}")
        normalized.append({"day": day["day"], "meals": [{"slot": slot, "recipe_id": meals[slot]} for slot in slots]})
    return normalized


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/locations/search")
def search_locations(query: str = Query(min_length=3, max_length=120)) -> dict[str, Any]:
    return {"locations": search_islamabad_locations(query)}


@router.get("/meta", response_model=MetaResponse)
def meta(request: Request) -> dict[str, Any]:
    catalogs = _catalogs(request)
    return {
        "dish_catalog": [
            {key: recipe[key] for key in ("recipe_id", "name_en", "name_ur", "tier")}
            for recipe in catalogs["recipe_list"]
        ],
        "pantry_staples": [
            {key: sku[key] for key in ("sku_id", "name_en", "name_ur")}
            for sku in catalogs["sku_list"] if sku.get("pantry_staple")
        ],
        "zones": [
            {key: zone[key] for key in ("zone_id", "name_en", "name_ur", "sectors")}
            for zone in catalogs["zone_list"]
        ],
        "slots_per_day": ["breakfast", "lunch", "dinner"],
        "dietary_options": list(DIETARY_OPTIONS),
    }


@router.post("/plan", response_model=PlanResponse)
async def create_plan(body: PlanRequest, request: Request) -> dict[str, Any]:
    catalogs = _catalogs(request)
    checked_exclusions = _validate_exclusions(body.excluded_sku_ids, catalogs)
    if body.lat is not None and not is_within_islamabad_boundary(body.lat, body.lng):
        raise HTTPException(status_code=422, detail="Location must be inside Islamabad Capital Territory")
    dietary_conditions = normalize_dietary_conditions(
        [*body.dietary_conditions, *parse_dietary_conditions(body.preferences_text)]
    )
    restricted_catalogs = _catalogs_for_conditions(catalogs, dietary_conditions)
    zone, matched_by = resolve_zone(
        catalogs["zones"], zone_id=body.zone_id, lat=body.lat, lng=body.lng,
    )
    request_data = body.model_dump()
    pantry_text = " ".join(filter(None, (body.pantry_text, body.already_at_home_text)))
    request_data["pantry_text"] = pantry_text
    request_data["dietary_conditions"] = dietary_conditions
    request_data["priority_recipe_ids"] = priority_recipe_ids(dietary_conditions)
    curated = await curate_plan(
        settings=request.app.state.settings, request=request_data, catalogs=restricted_catalogs,
    )
    if curated:
        schedule = curated["schedule"]
        ai_parsed = set(curated["parsed_excluded_sku_ids"])
        summary = curated["summary"]
        ai_used = True
    else:
        schedule = select_fallback_schedule(
            days=body.days, meals_per_day=body.meals_per_day, headcount=body.headcount,
            budget_pkr=body.budget_pkr, recipes=restricted_catalogs["recipes"],
            preferences_text=body.preferences_text, dietary_conditions=dietary_conditions,
        )
        ai_parsed = set()
        summary = None
        ai_used = False

    # Enforce the allow-list once more after the model result, even if an AI client
    # or future repair implementation returns a recipe outside the filtered set.
    schedule, _ = repair_schedule(
        schedule, days=body.days, meals_per_day=body.meals_per_day, headcount=body.headcount,
        budget_pkr=body.budget_pkr, recipes=restricted_catalogs["recipes"],
        preferences_text=body.preferences_text, dietary_conditions=dietary_conditions,
    )

    text_exclusions = parse_pantry_text(pantry_text, set(catalogs["skus"]))
    all_exclusions = checked_exclusions | text_exclusions | ai_parsed
    ranked = quote_all_stores(
        schedule=schedule, budget_pkr=body.budget_pkr, headcount=body.headcount,
        meals_per_day=body.meals_per_day, zone_id=zone["zone_id"],
        excluded_sku_ids=all_exclusions, catalogs=catalogs, dietary_conditions=dietary_conditions,
    )
    nearby_stores = discover_nearby_stores(
        zones=catalogs["zones"], zone_id=zone["zone_id"], stores=catalogs["stores"],
        lat=body.lat, lng=body.lng,
    )
    best_value_mix = compute_best_value_mix(
        schedule=schedule, budget_pkr=body.budget_pkr, headcount=body.headcount,
        meals_per_day=body.meals_per_day, zone_id=zone["zone_id"],
        excluded_sku_ids=all_exclusions, catalogs=catalogs,
        dietary_conditions=dietary_conditions, stores_ranked=ranked,
        nearby_stores=nearby_stores,
    )

    advisor_ai = None
    if ranked[0]["total_cost_pkr"] > body.budget_pkr:
        advisor_ai = await advise_bachat(
            settings=request.app.state.settings, budget_pkr=body.budget_pkr,
            schedule=schedule, cheapest_store=ranked[0], recipes=restricted_catalogs["recipes"],
            dietary_conditions=dietary_conditions,
        )
        if advisor_ai:
            ai_used = True
    advisor = _advisor(
        schedule=schedule, ranked=ranked, budget_pkr=body.budget_pkr,
        headcount=body.headcount, meals_per_day=body.meals_per_day, zone_id=zone["zone_id"],
        excluded_sku_ids=all_exclusions, catalogs=restricted_catalogs,
        dietary_conditions=dietary_conditions, ai_advice=advisor_ai,
    )
    summary_en, summary_ur = _plan_summaries(dietary_conditions, summary)
    effective = []
    for sku_id in sorted(all_exclusions):
        checkbox = sku_id in checked_exclusions
        from_text = sku_id in text_exclusions or sku_id in ai_parsed
        source = "checkbox_and_text" if checkbox and from_text else "checkbox" if checkbox else "text"
        sku = catalogs["skus"][sku_id]
        effective.append({"sku_id": sku_id, "name_en": sku["name_en"], "name_ur": sku["name_ur"], "source": source})
    return {
        "catalog_notice": CATALOG_NOTICE,
        "budget_pkr": body.budget_pkr,
        "days": body.days,
        "headcount": body.headcount,
        "meals_per_day": body.meals_per_day,
        "dietary_conditions": dietary_conditions,
        "disclaimer_en": DISCLAIMER_EN,
        "disclaimer_ur": DISCLAIMER_UR,
        "ai_used": ai_used,
        "resolved_zone": {
            "zone_id": zone["zone_id"], "name_en": zone["name_en"], "name_ur": zone["name_ur"],
            "matched_by": matched_by, "lat": body.lat, "lng": body.lng,
            "location_label": body.location_label,
        },
        "meal_plan": {
            "summary_en": summary_en, "summary_ur": summary_ur,
            "schedule": meal_plan_labels(schedule, catalogs["recipes"]),
        },
        "effective_excluded_skus": effective,
        "cart_items": ranked[0]["items"],
        "stores_ranked": ranked,
        "bachat_advisor": advisor,
        "gov_rates_meta": catalogs["gov_rates_meta"],
        "best_value_mix": best_value_mix,
    }


@router.post("/recalculate", response_model=PlanResponse)
def recalculate(body: RecalculateRequest, request: Request) -> dict[str, Any]:
    catalogs = _catalogs(request)
    checked_exclusions = _validate_exclusions(body.excluded_sku_ids, catalogs)
    if body.lat is not None and not is_within_islamabad_boundary(body.lat, body.lng):
        raise HTTPException(status_code=422, detail="Location must be inside Islamabad Capital Territory")
    dietary_conditions = normalize_dietary_conditions(body.dietary_conditions)
    restricted_catalogs = _catalogs_for_conditions(catalogs, dietary_conditions)
    schedule = _validate_recalculate_schedule(
        [day.model_dump() for day in body.schedule], meals_per_day=body.meals_per_day,
        catalogs=restricted_catalogs, all_recipe_ids=set(catalogs["recipes"]),
    )
    days = len(schedule)
    ranked = quote_all_stores(
        schedule=schedule, budget_pkr=body.budget_pkr, headcount=body.headcount,
        meals_per_day=body.meals_per_day, zone_id=body.zone_id,
        excluded_sku_ids=checked_exclusions, catalogs=catalogs,
        dietary_conditions=dietary_conditions,
    )
    nearby_stores = discover_nearby_stores(
        zones=catalogs["zones"], zone_id=body.zone_id, stores=catalogs["stores"],
        lat=body.lat, lng=body.lng,
    )
    best_value_mix = compute_best_value_mix(
        schedule=schedule, budget_pkr=body.budget_pkr, headcount=body.headcount,
        meals_per_day=body.meals_per_day, zone_id=body.zone_id,
        excluded_sku_ids=checked_exclusions, catalogs=catalogs,
        dietary_conditions=dietary_conditions, stores_ranked=ranked,
        nearby_stores=nearby_stores,
    )
    advisor = _advisor(
        schedule=schedule, ranked=ranked, budget_pkr=body.budget_pkr,
        headcount=body.headcount, meals_per_day=body.meals_per_day, zone_id=body.zone_id,
        excluded_sku_ids=checked_exclusions, catalogs=restricted_catalogs,
        dietary_conditions=dietary_conditions,
    )
    zone = catalogs["zones"][body.zone_id]
    effective = [
        {"sku_id": sku_id, "name_en": catalogs["skus"][sku_id]["name_en"],
         "name_ur": catalogs["skus"][sku_id]["name_ur"], "source": "checkbox"}
        for sku_id in sorted(checked_exclusions)
    ]
    summary_en, summary_ur = _plan_summaries(dietary_conditions)
    return {
        "catalog_notice": CATALOG_NOTICE,
        "budget_pkr": body.budget_pkr,
        "days": days,
        "headcount": body.headcount,
        "meals_per_day": body.meals_per_day,
        "dietary_conditions": dietary_conditions,
        "disclaimer_en": DISCLAIMER_EN,
        "disclaimer_ur": DISCLAIMER_UR,
        "ai_used": False,
        "resolved_zone": {
            "zone_id": body.zone_id,
            "name_en": zone["name_en"],
            "name_ur": zone["name_ur"],
            "matched_by": "gps_nearest" if body.lat is not None else "manual",
            "lat": body.lat,
            "lng": body.lng,
            "location_label": body.location_label,
        },
        "meal_plan": {
            "summary_en": summary_en,
            "summary_ur": summary_ur,
            "schedule": meal_plan_labels(schedule, catalogs["recipes"]),
        },
        "effective_excluded_skus": effective,
        "cart_items": ranked[0]["items"],
        "stores_ranked": ranked,
        "bachat_advisor": advisor,
        "gov_rates_meta": catalogs["gov_rates_meta"],
        "best_value_mix": best_value_mix,
    }
