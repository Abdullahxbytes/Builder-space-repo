from dataclasses import replace

from fastapi.testclient import TestClient

from app import location
from app.main import create_app
from app.routers import plan as plan_router


class GeoapifyResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def test_location_search_limits_suggestions_to_islamabad(monkeypatch):
    monkeypatch.setenv("GEOAPIFY_API_KEY", "test-geoapify-key")
    requests = []
    response = GeoapifyResponse({"results": [
        {
            "name": "Sihala",
            "formatted": "Al Makka City, Chak Kamdar 45800, Pakistan",
            "state": "Islamabad Capital Territory",
            "country_code": "pk",
            "lat": 33.55,
            "lon": 73.20,
        },
        {
            "formatted": "Sihala, Islamabad Capital Territory, Pakistan",
            "state": "Islamabad Capital Territory",
            "country_code": "pk",
            "lat": 33.55,
            "lon": 73.20,
        },
        {
            "formatted": "Sihala, Punjab, Pakistan",
            "state": "Punjab",
            "country_code": "pk",
            "lat": 33.48,
            "lon": 73.13,
        },
        {
            "formatted": "F-10, Islamabad Capital Territory, Pakistan",
            "state": "Islamabad Capital Territory",
            "country_code": "pk",
            "lat": 33.69,
            "lon": 73.00,
        },
    ]})

    def fake_get(url, *, params, timeout):
        requests.append((url, dict(params), timeout))
        return response

    monkeypatch.setattr(location.httpx, "get", fake_get)

    locations = location.search_islamabad_locations("  Sihala  ")

    assert [row["label"] for row in locations] == [
        "Sihala, Al Makka City, Chak Kamdar 45800, Pakistan",
        "Sihala, Islamabad Capital Territory, Pakistan",
    ]
    assert all(set(row) == {"label", "lat", "lng"} for row in locations)
    assert requests[0][0] == location.GEOAPIFY_GEOCODE_URL
    assert requests[0][1] == {
        "text": "Sihala, Islamabad",
        "filter": f"place:{location.ISLAMABAD_PLACE_ID}",
        "format": "json",
        "limit": 8,
        "apiKey": "test-geoapify-key",
    }
    assert requests[0][2] == 6.0


def test_locations_search_endpoint_and_minimum_query(monkeypatch):
    monkeypatch.setattr(
        plan_router,
        "search_islamabad_locations",
        lambda query: [{"label": query, "lat": 33.55, "lng": 73.20}],
    )
    app = create_app()
    app.state.settings = replace(app.state.settings, groq_api_key=None)

    with TestClient(app) as client:
        found = client.get("/api/v1/locations/search", params={"query": "Sihala"})
        too_short = client.get("/api/v1/locations/search", params={"query": "G-"})

    assert found.status_code == 200
    assert found.json() == {
        "locations": [{"label": "Sihala", "lat": 33.55, "lng": 73.20}],
    }
    assert too_short.status_code == 422


def test_ict_boundary_accepts_southern_northern_and_central_places():
    assert location.is_within_islamabad_boundary(33.5514835, 73.2010316)  # Sihala
    assert location.is_within_islamabad_boundary(33.681, 72.957)  # Tarnol
    assert location.is_within_islamabad_boundary(33.692304, 73.005147)  # F-10
    assert not location.is_within_islamabad_boundary(33.6007, 73.0679)  # Rawalpindi


def test_plan_and_recalculate_reject_coordinates_outside_ict(monkeypatch):
    monkeypatch.setattr(plan_router, "discover_nearby_stores", lambda **kwargs: [])
    app = create_app()
    app.state.settings = replace(app.state.settings, groq_api_key=None)

    with TestClient(app) as client:
        outside_plan = client.post("/api/v1/plan", json={
            "budget_pkr": 5000,
            "days": 1,
            "headcount": 2,
            "meals_per_day": 2,
            "zone_id": None,
            "lat": 33.6007,
            "lng": 73.0679,
        })
        planned = client.post("/api/v1/plan", json={
            "budget_pkr": 5000,
            "days": 1,
            "headcount": 2,
            "meals_per_day": 2,
            "zone_id": "G_SECTORS",
        }).json()
        schedule = [{
            "day": day["day"],
            "meals": [
                {"slot": meal["slot"], "recipe_id": meal["recipe_id"]}
                for meal in day["meals"]
            ],
        } for day in planned["meal_plan"]["schedule"]]
        outside_recalculation = client.post("/api/v1/recalculate", json={
            "budget_pkr": planned["budget_pkr"],
            "headcount": planned["headcount"],
            "meals_per_day": planned["meals_per_day"],
            "zone_id": planned["resolved_zone"]["zone_id"],
            "lat": 33.6007,
            "lng": 73.0679,
            "dietary_conditions": planned["dietary_conditions"],
            "excluded_sku_ids": [],
            "schedule": schedule,
        })

    assert outside_plan.status_code == 422
    assert outside_recalculation.status_code == 422


def test_plan_and_recalculate_keep_exact_selected_area(monkeypatch):
    discovered = []

    def fake_discover(**kwargs):
        discovered.append(kwargs)
        return []

    monkeypatch.setattr(plan_router, "discover_nearby_stores", fake_discover)
    app = create_app()
    app.state.settings = replace(app.state.settings, groq_api_key=None)

    with TestClient(app) as client:
        planned = client.post("/api/v1/plan", json={
            "budget_pkr": 5000,
            "days": 1,
            "headcount": 2,
            "meals_per_day": 2,
            "zone_id": None,
            "lat": 33.55,
            "lng": 73.20,
            "location_label": "Sihala, Islamabad",
        })
        assert planned.status_code == 200
        plan = planned.json()
        schedule = [{
            "day": day["day"],
            "meals": [
                {"slot": meal["slot"], "recipe_id": meal["recipe_id"]}
                for meal in day["meals"]
            ],
        } for day in plan["meal_plan"]["schedule"]]
        recalculated = client.post("/api/v1/recalculate", json={
            "budget_pkr": plan["budget_pkr"],
            "headcount": plan["headcount"],
            "meals_per_day": plan["meals_per_day"],
            "zone_id": plan["resolved_zone"]["zone_id"],
            "lat": plan["resolved_zone"]["lat"],
            "lng": plan["resolved_zone"]["lng"],
            "location_label": plan["resolved_zone"]["location_label"],
            "dietary_conditions": plan["dietary_conditions"],
            "excluded_sku_ids": [],
            "schedule": schedule,
        })

    assert recalculated.status_code == 200
    for response in (plan, recalculated.json()):
        assert response["resolved_zone"]["lat"] == 33.55
        assert response["resolved_zone"]["lng"] == 73.20
        assert response["resolved_zone"]["location_label"] == "Sihala, Islamabad"
    assert [(call["lat"], call["lng"]) for call in discovered] == [
        (33.55, 73.20),
        (33.55, 73.20),
    ]
