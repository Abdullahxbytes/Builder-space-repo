from dataclasses import replace
from time import perf_counter

from fastapi.testclient import TestClient

from app.data_loader import REQUIRED_RECIPE_IDS, load_catalogs
from app.dietary import DIETARY_OPTIONS
from app.main import create_app


def _client():
    app = create_app()
    app.state.settings = replace(app.state.settings, groq_api_key=None)
    return TestClient(app)


def test_health_and_meta_load_curated_catalogs():
    with _client() as client:
        assert client.get("/api/v1/health").json() == {"status": "ok"}
        response = client.get("/api/v1/meta")
        assert client.get("/docs").status_code == 200
        assert client.get("/openapi.json").status_code == 200
        cors = client.options("/api/v1/plan", headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        })
    assert response.status_code == 200
    body = response.json()
    assert len(body["dish_catalog"]) == 15
    assert {dish["recipe_id"] for dish in body["dish_catalog"]} == REQUIRED_RECIPE_IDS
    assert all(dish["name_en"].strip() and dish["name_ur"].strip() for dish in body["dish_catalog"])
    assert len(body["dietary_options"]) == 9
    assert body["dietary_options"] == list(DIETARY_OPTIONS)
    assert {zone["zone_id"] for zone in body["zones"]} == {
        "F_SECTORS", "G_SECTORS", "I_SECTORS", "E_SECTORS", "BLUE_AREA", "DHA_BAHRIA",
    }
    assert cors.status_code == 200
    assert cors.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_plan_uses_fallback_and_returns_ranked_store_payload():
    with _client() as client:
        response = client.post("/api/v1/plan", json={
            "budget_pkr": 8000,
            "days": 2,
            "headcount": 3,
            "meals_per_day": 2,
            "zone_id": "G_SECTORS",
            "preferences_text": "zyada daal",
            "excluded_sku_ids": [],
            "already_at_home_text": "ghar mein namak aur haldi hain",
        })
    assert response.status_code == 200
    body = response.json()
    assert body["ai_used"] is False
    assert body["bachat_advisor"]["triggered"] is False
    assert [store["rank"] for store in body["stores_ranked"]] == [1, 2, 3, 4, 5]
    assert all(store["purchaseable"] for store in body["stores_ranked"])
    assert {row["sku_id"] for row in body["effective_excluded_skus"]} >= {"salt", "turmeric"}
    assert len(body["meal_plan"]["schedule"]) == 2
    assert all(len(day["meals"]) == 2 for day in body["meal_plan"]["schedule"])
    assert body["stores_ranked"][0]["total_cost_pkr"] == (
        body["stores_ranked"][0]["items_subtotal_pkr"] + body["stores_ranked"][0]["delivery_fee_pkr"]
    )
    assert body["cart_items"] == body["stores_ranked"][0]["items"]
    assert body["gov_rates_meta"]["usc_status"].startswith("inactive")
    assert body["gov_rates_meta"]["pbs_week_ended_on"] == "2026-12-10"
    assert body["gov_rates_meta"]["pbs_rates_count"] >= 1
    assert body["best_value_mix"] is None


def test_recalculate_accepts_schedule_and_applies_pantry_exclusion():
    with _client() as client:
        planned = client.post("/api/v1/plan", json={
            "budget_pkr": 8000, "days": 1, "headcount": 2, "meals_per_day": 2,
            "zone_id": "F_SECTORS",
        }).json()
        schedule = [
            {"day": day["day"], "meals": [
                {"slot": meal["slot"], "recipe_id": meal["recipe_id"]} for meal in day["meals"]
            ]}
            for day in planned["meal_plan"]["schedule"]
        ]
        response = client.post("/api/v1/recalculate", json={
            "budget_pkr": 8000, "headcount": 2, "meals_per_day": 2,
            "zone_id": "F_SECTORS", "excluded_sku_ids": ["salt"], "schedule": schedule,
            "dietary_conditions": planned["dietary_conditions"],
        })
    assert response.status_code == 200
    body = response.json()
    assert body["ai_used"] is False
    assert body["effective_excluded_skus"][0]["sku_id"] == "salt"
    assert all("salt" not in {item["sku_id"] for item in store["items"]} for store in body["stores_ranked"])
    assert body["cart_items"] == body["stores_ranked"][0]["items"]
    assert "best_value_mix" in body
    assert "gov_rates_meta" in body


def test_plan_rejects_invalid_bounds_and_unknown_exclusions():
    with _client() as client:
        invalid_days = client.post("/api/v1/plan", json={
            "budget_pkr": 800, "days": 15, "headcount": 2, "meals_per_day": 2,
            "zone_id": "G_SECTORS",
        })
        unknown_sku = client.post("/api/v1/plan", json={
            "budget_pkr": 800, "days": 1, "headcount": 2, "meals_per_day": 2,
            "zone_id": "G_SECTORS", "excluded_sku_ids": ["invented_sku"],
        })
    assert invalid_days.status_code == 422
    assert unknown_sku.status_code == 422


def test_plan_uses_gps_zone_when_coordinates_are_present():
    with _client() as client:
        response = client.post("/api/v1/plan", json={
            "budget_pkr": 5000, "days": 1, "headcount": 2, "meals_per_day": 2,
            "zone_id": None, "lat": 33.729, "lng": 73.075,
        })
    assert response.status_code == 200
    body = response.json()
    assert body["resolved_zone"]["zone_id"] == "F_SECTORS"
    assert body["resolved_zone"]["matched_by"] == "gps_nearest"
    catalogs = load_catalogs()
    for row in body["stores_ranked"]:
        store = catalogs["stores"][row["store_id"]]
        expected_fee = (
            0 if row["items_subtotal_pkr"] >= store["free_delivery_threshold_pkr"]
            else store["zone_fees"]["F_SECTORS"]
        )
        assert row["delivery_fee_pkr"] == expected_fee


def test_plan_combines_checkbox_and_pantry_text_exclusions_for_every_store():
    with _client() as client:
        response = client.post("/api/v1/plan", json={
            "budget_pkr": 8000,
            "days": 1,
            "headcount": 4,
            "meals_per_day": 2,
            "zone_id": "G_SECTORS",
            "excluded_sku_ids": ["onions"],
            "pantry_text": "ghar mein 5kg aata, namak aur haldi pari hai",
        })

    assert response.status_code == 200
    body = response.json()
    assert body["stores_ranked"][0]["total_cost_pkr"] <= body["budget_pkr"]
    excluded = {row["sku_id"] for row in body["effective_excluded_skus"]}
    assert excluded >= {"atta_wheat", "salt", "turmeric", "onions"}
    assert all(
        excluded.isdisjoint({item["sku_id"] for item in store["items"]})
        for store in body["stores_ranked"]
    )
    assert body["cart_items"] == body["stores_ranked"][0]["items"]


def test_over_budget_advisor_swap_recalculates_in_under_50ms():
    with _client() as client:
        planned = client.post("/api/v1/plan", json={
            "budget_pkr": 500,
            "days": 2,
            "headcount": 10,
            "meals_per_day": 2,
            "zone_id": "G_SECTORS",
        })
        assert planned.status_code == 200
        plan = planned.json()
        assert plan["ai_used"] is False
        advisor = plan["bachat_advisor"]
        assert advisor["triggered"] is True
        assert advisor["tip_en"]
        assert advisor["tip_ur"]
        assert "Sab se sasta" in advisor["tip_ur"]
        assert advisor["suggested_swap"] is not None

        swap = advisor["suggested_swap"]
        schedule = [
            {"day": day["day"], "meals": [
                {"slot": meal["slot"], "recipe_id": swap["add_recipe_id"]
                 if (day["day"], meal["slot"], meal["recipe_id"])
                 == (swap["day"], swap["slot"], swap["remove_recipe_id"])
                 else meal["recipe_id"]}
                for meal in day["meals"]
            ]}
            for day in plan["meal_plan"]["schedule"]
        ]
        started = perf_counter()
        recalculated = client.post("/api/v1/recalculate", json={
            "budget_pkr": plan["budget_pkr"],
            "headcount": plan["headcount"],
            "meals_per_day": plan["meals_per_day"],
            "zone_id": plan["resolved_zone"]["zone_id"],
            "excluded_sku_ids": [row["sku_id"] for row in plan["effective_excluded_skus"]],
            "dietary_conditions": plan["dietary_conditions"],
            "schedule": schedule,
        })
        elapsed_ms = (perf_counter() - started) * 1000

    assert recalculated.status_code == 200
    assert elapsed_ms < 50, f"recalculate took {elapsed_ms:.2f}ms"
    after_same_store = next(
        row for row in recalculated.json()["stores_ranked"]
        if row["store_id"] == plan["stores_ranked"][0]["store_id"]
    )
    assert (
        plan["stores_ranked"][0]["total_cost_pkr"] - after_same_store["total_cost_pkr"]
        == swap["estimated_savings_pkr"]
    )
