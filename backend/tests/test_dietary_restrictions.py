import asyncio
from dataclasses import replace

from fastapi.testclient import TestClient
import pytest

from app.config import get_settings
from app.data_loader import load_catalogs
from app.dietary import (
    DIETARY_OPTIONS,
    SAFE_FALLBACK_RECIPE_IDS,
    allowed_recipe_catalog,
    normalize_dietary_conditions,
)
from app.groq_service import curate_plan, parse_dietary_conditions
from app.main import create_app
from app.pricing_engine import aggregate_requirements


def _client():
    app = create_app()
    app.state.settings = replace(app.state.settings, groq_api_key=None)
    return TestClient(app)


def _schedule(*recipe_ids: str, days: int = 1):
    rows = []
    for day in range(1, days + 1):
        rows.append({
            "day": day,
            "meals": [
                {"slot": "lunch", "recipe_id": recipe_ids[0]},
                {"slot": "dinner", "recipe_id": recipe_ids[1]},
            ],
        })
    return rows


def test_high_bp_parsing_exclusions_and_deterministic_quantity_reductions(monkeypatch):
    catalogs = load_catalogs()
    schedule = _schedule("daal_channa", "aloo_mutter")
    normal = aggregate_requirements(
        schedule=schedule, headcount=4, meals_per_day=2, recipes=catalogs["recipes"],
    )
    high_bp = aggregate_requirements(
        schedule=schedule, headcount=4, meals_per_day=2, recipes=catalogs["recipes"],
        dietary_conditions=["high_bp"],
    )
    assert high_bp["salt"] == normal["salt"] * 0.5
    assert high_bp["cooking_oil"] == normal["cooking_oil"] * 0.75
    assert parse_dietary_conditions("walid ka bp high rehta hai") == ["high_bp"]
    assert parse_dietary_conditions("blood pressure zyada hai, namak kam") == ["high_bp"]

    captured = {}

    async def fake_curate_plan(*, settings, request, catalogs):
        captured["allowed_recipe_ids"] = set(catalogs["recipes"])
        return {
            "schedule": [{"day": 1, "meals": [
                {"slot": "lunch", "recipe_id": "chicken_karahi"},
                {"slot": "dinner", "recipe_id": "daal_channa"},
            ]}],
            "parsed_excluded_sku_ids": [],
            "summary": {"summary_en": "Plan", "summary_ur": "Plan"},
        }

    monkeypatch.setattr("app.routers.plan.curate_plan", fake_curate_plan)
    with _client() as client:
        response = client.post("/api/v1/plan", json={
            "budget_pkr": 8000, "days": 1, "headcount": 2, "meals_per_day": 2,
            "zone_id": "G_SECTORS", "preferences_text": "walid ka bp high rehta hai",
        })

    assert response.status_code == 200, response.text
    body = response.json()
    assert {"chicken_karahi", "chicken_nihari"}.isdisjoint(captured["allowed_recipe_ids"])
    assert body["dietary_conditions"] == ["high_bp"]
    assert all(
        meal["recipe_id"] not in {"chicken_karahi", "chicken_nihari"}
        for day in body["meal_plan"]["schedule"] for meal in day["meals"]
    )


@pytest.mark.parametrize(("text", "condition_id"), [
    ("sugar", "diabetic_friendly"),
    ("anday se allergy", "no_eggs"),
    ("doodh dahi", "no_dairy"),
    ("gandum", "gluten_free"),
    ("uric acid", "low_uric_acid"),
    ("chicken nahi", "vegetarian"),
    ("tezabiyat", "low_spice_gerd"),
    ("kam mirch", "low_spice_gerd"),
])
def test_roman_urdu_keyword_fallback_maps_all_other_conditions(text, condition_id):
    assert parse_dietary_conditions(text) == [condition_id]


def test_low_bp_keeps_salt_adds_yogurt_unless_no_dairy_and_parses_roman_urdu():
    catalogs = load_catalogs()
    schedule = _schedule("daal_channa", "aloo_mutter", days=2)
    normal = aggregate_requirements(
        schedule=schedule, headcount=3, meals_per_day=2, recipes=catalogs["recipes"],
    )
    low_bp = aggregate_requirements(
        schedule=schedule, headcount=3, meals_per_day=2, recipes=catalogs["recipes"],
        dietary_conditions=["low_bp"],
    )
    assert low_bp["salt"] == normal["salt"]
    assert low_bp["yogurt"] == normal.get("yogurt", 0) + 100 * 3 * 2
    low_bp_no_dairy = aggregate_requirements(
        schedule=schedule, headcount=3, meals_per_day=2, recipes=catalogs["recipes"],
        dietary_conditions=["low_bp", "no_dairy"],
    )
    assert low_bp_no_dairy["salt"] == normal["salt"]
    assert "yogurt" not in low_bp_no_dairy
    assert parse_dietary_conditions("ami ko low bp rehta hai") == ["low_bp"]
    assert parse_dietary_conditions("blood pressure kam aur chakkar aate hain") == ["low_bp"]

    with _client() as client:
        response = client.post("/api/v1/plan", json={
            "budget_pkr": 8000, "days": 2, "headcount": 3, "meals_per_day": 2,
            "zone_id": "G_SECTORS", "preferences_text": "ami ko low bp rehta hai",
        })
    assert response.status_code == 200
    assert response.json()["dietary_conditions"] == ["low_bp"]


def test_all_nine_recipe_exclusion_sets_and_safe_fallback_floor():
    catalogs = load_catalogs()
    expected_exclusions = {
        "high_bp": {"chicken_karahi", "chicken_nihari"},
        "low_bp": set(),
        "diabetic_friendly": {"chicken_pulao"},
        "no_eggs": {"aloo_anday", "anda_chana"},
        "no_dairy": {"kadhi_pakora", "chicken_qorma", "chicken_handi", "chicken_pulao", "aloo_chicken"},
        "gluten_free": {"chicken_nihari"},
        "low_uric_acid": {"daal_mash", "aloo_palak", "white_chanay", "anda_chana"},
        "vegetarian": {"chicken_pulao", "aloo_chicken", "chicken_karahi", "chicken_qorma", "chicken_handi", "chicken_nihari"},
        "low_spice_gerd": {"chicken_karahi", "chicken_nihari", "white_chanay"},
    }
    options = {row["condition_id"] for row in DIETARY_OPTIONS}
    assert options == set(expected_exclusions)
    assert DIETARY_OPTIONS == (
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
    for condition_id, excluded in expected_exclusions.items():
        allowed = allowed_recipe_catalog(catalogs["recipes"], [condition_id])
        assert set(catalogs["recipes"]) - set(allowed) == excluded
        assert SAFE_FALLBACK_RECIPE_IDS <= set(allowed)

    all_active = allowed_recipe_catalog(catalogs["recipes"], list(options))
    assert SAFE_FALLBACK_RECIPE_IDS <= set(all_active)
    assert len(allowed_recipe_catalog(catalogs["recipes"], ["gluten_free"])) == 14


def test_mutually_exclusive_bp_rules_use_high_bp_precedence():
    assert normalize_dietary_conditions(["low_bp", "high_bp", "low_bp"]) == ["high_bp"]
    catalogs = load_catalogs()
    schedule = _schedule("daal_channa", "aloo_mutter")
    normal = aggregate_requirements(
        schedule=schedule, headcount=2, meals_per_day=2, recipes=catalogs["recipes"],
    )
    both = aggregate_requirements(
        schedule=schedule, headcount=2, meals_per_day=2, recipes=catalogs["recipes"],
        dietary_conditions=["low_bp", "high_bp"],
    )
    assert both["salt"] == normal["salt"] * 0.5
    assert both.get("yogurt", 0) == normal.get("yogurt", 0)

    with _client() as client:
        response = client.post("/api/v1/plan", json={
            "budget_pkr": 8000, "days": 1, "headcount": 2, "meals_per_day": 2,
            "zone_id": "G_SECTORS", "dietary_conditions": ["low_bp", "high_bp"],
        })
    assert response.status_code == 200
    assert response.json()["dietary_conditions"] == ["high_bp"]


def test_breakfast_allergy_dietary_quantities_and_gluten_substitution():
    catalogs = load_catalogs()
    schedule = _schedule("daal_channa", "aloo_mutter")
    standard_breakfast = aggregate_requirements(
        schedule=schedule, headcount=2, meals_per_day=3, recipes=catalogs["recipes"],
    )
    diabetic = aggregate_requirements(
        schedule=schedule, headcount=2, meals_per_day=3, recipes=catalogs["recipes"],
        dietary_conditions=["diabetic_friendly"],
    )
    no_eggs = aggregate_requirements(
        schedule=schedule, headcount=2, meals_per_day=3, recipes=catalogs["recipes"],
        dietary_conditions=["no_eggs"],
    )
    no_dairy = aggregate_requirements(
        schedule=schedule, headcount=2, meals_per_day=3, recipes=catalogs["recipes"],
        dietary_conditions=["no_dairy"],
    )
    assert standard_breakfast["sugar"] == 20
    assert "sugar" not in diabetic
    assert "eggs" not in no_eggs
    assert {"yogurt", "milk_pack"}.isdisjoint(no_dairy)

    gluten_catalog = allowed_recipe_catalog(catalogs["recipes"], ["gluten_free"])
    all_safe_dishes = [{"day": 1, "meals": [
        {"slot": "lunch", "recipe_id": recipe_id} for recipe_id in gluten_catalog
    ]}]
    standard = aggregate_requirements(
        schedule=all_safe_dishes, headcount=1, meals_per_day=2, recipes=catalogs["recipes"],
    )
    converted = aggregate_requirements(
        schedule=all_safe_dishes, headcount=1, meals_per_day=2, recipes=catalogs["recipes"],
        dietary_conditions=["gluten_free"],
    )
    assert "atta_wheat" not in converted
    assert converted["basmati_rice"] == standard.get("basmati_rice", 0) + standard["atta_wheat"] * 100 / 120

    mild = aggregate_requirements(
        schedule=schedule, headcount=2, meals_per_day=2, recipes=catalogs["recipes"],
        dietary_conditions=["low_spice_gerd"],
    )
    normal = aggregate_requirements(
        schedule=schedule, headcount=2, meals_per_day=2, recipes=catalogs["recipes"],
    )
    assert mild["red_chili"] == normal["red_chili"] * 0.5
    assert mild.get("garam_masala", 0) == normal.get("garam_masala", 0) * 0.5


def test_recalculate_requires_conditions_and_rejects_disallowed_schedule_recipes():
    with _client() as client:
        planned = client.post("/api/v1/plan", json={
            "budget_pkr": 8000, "days": 1, "headcount": 2, "meals_per_day": 2,
            "zone_id": "G_SECTORS", "dietary_conditions": ["high_bp"],
        }).json()
        safe_schedule = [{"day": day["day"], "meals": [
            {"slot": meal["slot"], "recipe_id": meal["recipe_id"]}
            for meal in day["meals"]
        ]} for day in planned["meal_plan"]["schedule"]]
        common = {
            "budget_pkr": planned["budget_pkr"], "headcount": planned["headcount"],
            "meals_per_day": planned["meals_per_day"], "zone_id": "G_SECTORS",
            "excluded_sku_ids": [], "schedule": safe_schedule,
        }
        missing_conditions = client.post("/api/v1/recalculate", json=common)
        valid = client.post("/api/v1/recalculate", json={
            **common, "dietary_conditions": planned["dietary_conditions"],
        })
        unsafe_schedule = [{"day": 1, "meals": [
            {"slot": "lunch", "recipe_id": "chicken_karahi"},
            {"slot": "dinner", "recipe_id": "daal_channa"},
        ]}]
        unsafe = client.post("/api/v1/recalculate", json={
            **common, "schedule": unsafe_schedule,
            "dietary_conditions": planned["dietary_conditions"],
        })

    assert missing_conditions.status_code == 422
    assert valid.status_code == 200
    assert valid.json()["dietary_conditions"] == ["high_bp"]
    assert valid.json()["disclaimer_en"] and valid.json()["disclaimer_ur"]
    assert unsafe.status_code == 422
    assert "conflicts with dietary_conditions" in unsafe.json()["detail"]


def test_groq_is_given_filtered_catalog_and_bachat_swap_is_rechecked(monkeypatch):
    captured = {}

    async def fake_curate_plan(*, settings, request, catalogs):
        captured["plan_catalog"] = set(catalogs["recipes"])
        return {
            "schedule": [{"day": 1, "meals": [
                {"slot": "lunch", "recipe_id": "chicken_karahi"},
                {"slot": "dinner", "recipe_id": "daal_masoor"},
            ]}],
            "parsed_excluded_sku_ids": [],
            "summary": {
                "summary_en": "Try chicken karahi for this schedule.",
                "summary_ur": "Chicken karahi banayein.",
            },
        }

    async def fake_advise_bachat(*, settings, budget_pkr, schedule, cheapest_store, recipes, dietary_conditions):
        captured["advisor_catalog"] = set(recipes)
        return {
            "tip_en": "Try chicken nihari instead.",
            "tip_ur": "Chicken nihari khayein.",
            "suggested_swap": {
                "day": 1, "slot": "dinner", "remove_recipe_id": "daal_masoor",
                "add_recipe_id": "chicken_nihari",
            },
        }

    monkeypatch.setattr("app.routers.plan.curate_plan", fake_curate_plan)
    monkeypatch.setattr("app.routers.plan.advise_bachat", fake_advise_bachat)
    with _client() as client:
        response = client.post("/api/v1/plan", json={
            "budget_pkr": 500, "days": 1, "headcount": 15, "meals_per_day": 2,
            "zone_id": "G_SECTORS", "dietary_conditions": ["high_bp"],
        })

    assert response.status_code == 200, response.text
    body = response.json()
    assert {"chicken_karahi", "chicken_nihari"}.isdisjoint(captured["plan_catalog"])
    assert {"chicken_karahi", "chicken_nihari"}.isdisjoint(captured["advisor_catalog"])
    assert body["bachat_advisor"]["triggered"] is True
    assert "karahi" not in body["meal_plan"]["summary_en"].casefold()
    assert "karahi" not in body["meal_plan"]["summary_ur"].casefold()
    assert body["disclaimer_en"] and body["disclaimer_ur"]
    swap = body["bachat_advisor"]["suggested_swap"]
    assert swap is None or swap["add_recipe_id"] not in {"chicken_karahi", "chicken_nihari"}
    assert "nihari" not in body["bachat_advisor"]["tip_en"].casefold()
    assert "nihari" not in body["bachat_advisor"]["tip_ur"].casefold()


def test_groq_schedule_repair_enforces_filtered_recipe_allow_list(monkeypatch):
    catalogs = load_catalogs()
    allowed = allowed_recipe_catalog(catalogs["recipes"], ["high_bp"])
    filtered_catalogs = {**catalogs, "recipes": allowed, "recipe_list": list(allowed.values())}
    captured = {}

    async def fake_completion(*, settings, system_prompt, user_payload):
        captured["prompt"] = system_prompt
        captured["payload"] = user_payload
        return {
            "schedule": [{"day": 1, "meals": [
                {"slot": "lunch", "recipe_id": "chicken_karahi"},
                {"slot": "dinner", "recipe_id": "daal_channa"},
            ]}],
            "parsed_excluded_sku_ids": [],
            "summary_en": "Plan", "summary_ur": "Plan",
        }

    monkeypatch.setattr("app.groq_service._completion", fake_completion)
    result = asyncio.run(curate_plan(
        settings=replace(get_settings(), groq_api_key="test"),
        request={
            "budget_pkr": 8000, "days": 1, "headcount": 2, "meals_per_day": 2,
            "preferences_text": "", "dietary_conditions": ["high_bp"],
            "priority_recipe_ids": ["aloo_palak", "daal_channa"],
        },
        catalogs=filtered_catalogs,
    ))

    assert "already filtered" in captured["prompt"]
    assert captured["payload"]["dietary_conditions"] == ["high_bp"]
    assert "chicken_karahi" not in {row["recipe_id"] for row in captured["payload"]["recipe_catalog"]}
    assert all(
        meal["recipe_id"] != "chicken_karahi"
        for day in result["schedule"] for meal in day["meals"]
    )
