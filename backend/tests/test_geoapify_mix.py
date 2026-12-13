from __future__ import annotations

from dataclasses import replace

from fastapi.testclient import TestClient

from app import location
from app.data_loader import load_catalogs
from app.local_mix import compute_best_value_mix
from app.main import create_app


class GeoapifyResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def _feature(name: str, lat: float, lng: float) -> dict:
    return {
        "type": "Feature",
        "properties": {
            "name": name,
            "address_line1": name,
            "formatted": f"{name}, Islamabad",
            "lat": lat,
            "lon": lng,
        },
        "geometry": {"type": "Point", "coordinates": [lng, lat]},
    }


def test_geoapify_cache_channels_split_and_plan_response(monkeypatch):
    monkeypatch.setenv("GEOAPIFY_API_KEY", "test-geoapify-key")
    monkeypatch.setattr(location, "_GEOAPIFY_CACHE", {})
    catalogs = load_catalogs()
    bakery = _feature("Jameel Mithai", 33.7001, 73.0580)
    bakery["properties"]["categories"] = ["commercial.food_and_drink.bakery"]
    juice_shop = _feature("Fresh Juice Point", 33.7000, 73.0580)
    juice_shop["properties"]["categories"] = ["commercial.food_and_drink.drinks"]
    miscategorized_juice_shop = _feature("Rana Refreshments", 33.7003, 73.0581)
    miscategorized_juice_shop["properties"]["categories"] = [
        "commercial.convenience", "commercial.food_and_drink.drinks",
    ]
    general_store = _feature("G-11 General Store", 33.7006, 73.0584)
    general_store["properties"]["categories"] = ["commercial.convenience"]
    mini_mart = _feature("G-11 Mini Mart", 33.7005, 73.0582)
    mini_mart["properties"]["categories"] = ["commercial.convenience"]
    karyana = _feature("G-11 Karyana", 33.7015, 73.0588)
    karyana["properties"]["categories"] = ["commercial.convenience"]
    imtiaz = _feature("Imtiaz Super Market G-11", 33.7010, 73.0590)
    imtiaz["properties"]["categories"] = ["commercial.supermarket"]
    payload = {"features": [
        bakery,
        juice_shop,
        miscategorized_juice_shop,
        _feature("Utility Store G-11 Markaz", 33.7002, 73.0582),
        general_store,
        mini_mart,
        karyana,
        imtiaz,
    ]}
    requests = []

    def fake_get(url, *, params, timeout):
        requests.append((url, dict(params), timeout))
        requested_categories = params["categories"].split(",")
        features = [
            feature for feature in payload["features"]
            if any(
                category == requested or category.startswith(f"{requested}.")
                for category in feature["properties"].get("categories", [])
                for requested in requested_categories
            )
        ]
        return GeoapifyResponse({"features": features})

    monkeypatch.setattr(location.httpx, "get", fake_get)
    nearby = location.discover_nearby_stores(
        zones=catalogs["zones"], zone_id="G_SECTORS", stores=catalogs["stores"],
    )
    nearby_again = location.discover_nearby_stores(
        zones=catalogs["zones"], zone_id="G_SECTORS", stores=catalogs["stores"],
        lat=33.704, lng=73.061,
    )
    assert len(requests) == 2
    assert all(request[0] == "https://api.geoapify.com/v2/places" for request in requests)
    assert {request[1]["categories"] for request in requests} == {
        "commercial.supermarket",
        "commercial.convenience,commercial.food_and_drink",
    }
    assert all(request[1]["filter"] == "circle:73.058,33.7,3000" for request in requests)
    assert all(request[1]["bias"] == "proximity:73.058,33.7" for request in requests)
    assert all(request[1]["limit"] == 25 for request in requests)
    assert all(request[1]["apiKey"] == "test-geoapify-key" for request in requests)
    assert [poi["channel"] for poi in nearby] == ["local_karyana", "supermarket"]
    assert nearby[0]["name"] == "G-11 Mini Mart"
    assert nearby[1]["store_id"] == "imtiaz"
    assert all("juice" not in poi["name"].casefold() for poi in nearby)
    assert all(poi["name"] != "Rana Refreshments" for poi in nearby)
    assert location._channel_for_name(
        "Fresh Juice Point", feature_categories=["commercial.food_and_drink.drinks"],
    ) is None
    assert location._channel_for_name("Unknown Business", feature_categories=[]) is None
    assert location._channel_for_name("Awan General Store") == "local_karyana"
    assert location._channel_for_name("F-11 Cash & Carry") == "local_karyana"
    assert location._channel_for_name("Shahbaz Mart") == "local_karyana"
    assert location._channel_for_name("Utility Store G-11") is None
    assert location._channel_for_name("Al Fatah") == "supermarket"
    assert location._supermarket_store_id("Al Fatah", catalogs["stores"]) == "alfatah"
    assert all(round(poi["distance_km"], 1) == poi["distance_km"] for poi in nearby_again)

    mix_catalogs = load_catalogs()
    mix_catalogs["recipes"]["geo_mix_fixture"] = {
        "recipe_id": "geo_mix_fixture",
        "ingredients": [
            {"sku_id": "atta_wheat", "quantity_per_serving": 100, "unit": "g"},
            {"sku_id": "potatoes", "quantity_per_serving": 100, "unit": "g"},
            {"sku_id": "bread", "quantity_per_serving": 1, "unit": "pcs"},
        ],
    }
    mix_catalogs["gov_rates"]["sources"]["usc"]["rates"] = [{
        "sku_id": "atta_wheat", "pack_size": 1000, "unit": "g", "price_pkr": 1,
        "label": "USC test pack",
    }]
    mix_catalogs["gov_rates"]["sources"]["pbs"]["rates"] = [{
        "sku_id": "potatoes", "pack_size": 1000, "unit": "g", "price_pkr": 1,
        "label": "PBS test pack",
    }]
    fixture_mix = compute_best_value_mix(
        schedule=[{"day": 1, "meals": [{"slot": "lunch", "recipe_id": "geo_mix_fixture"}]}],
        budget_pkr=3000,
        headcount=1,
        meals_per_day=2,
        zone_id="G_SECTORS",
        excluded_sku_ids=set(),
        catalogs=mix_catalogs,
        stores_ranked=[{"total_cost_pkr": 3000}],
        nearby_stores=nearby,
    )
    assert fixture_mix is not None
    assert [stop["channel"] for stop in fixture_mix["stops"]] == ["local_karyana", "supermarket"]
    assert fixture_mix["is_complete"] is True
    assert fixture_mix["unpriced_items"] == []
    nearby_stop = fixture_mix["stops"][0]
    assert nearby_stop["name"] == "G-11 Mini Mart"
    assert {item["sku_id"] for item in nearby_stop["items"]} == {"atta_wheat", "potatoes"}
    assert {item["price_source"] for item in nearby_stop["items"]} == {
        "usc_listing_reference", "pbs_spi_survey",
    }

    partial_catalogs = load_catalogs()
    partial_catalogs["recipes"]["partial_mix_fixture"] = {
        "recipe_id": "partial_mix_fixture",
        "ingredients": [
            {"sku_id": "atta_wheat", "quantity_per_serving": 100, "unit": "g"},
            {"sku_id": "coriander_leaves", "quantity_per_serving": 10, "unit": "g"},
        ],
    }
    partial_mix = compute_best_value_mix(
        schedule=[{"day": 1, "meals": [{"slot": "lunch", "recipe_id": "partial_mix_fixture"}]}],
        budget_pkr=3000,
        headcount=1,
        meals_per_day=2,
        zone_id="F_SECTORS",
        excluded_sku_ids=set(),
        catalogs=partial_catalogs,
        stores_ranked=[{"total_cost_pkr": 3000}],
        nearby_stores=[nearby[0]],
    )
    assert partial_mix is not None
    assert partial_mix["is_complete"] is False
    assert partial_mix["total_mix_cost_pkr"] is None
    assert partial_mix["savings_vs_best_single_store_pkr"] is None
    assert [row["sku_id"] for row in partial_mix["unpriced_items"]] == ["coriander_leaves"]
    assert partial_mix["stops"][0]["name"] == "G-11 Mini Mart"
    assert [item["sku_id"] for item in partial_mix["stops"][0]["items"]] == ["atta_wheat"]
    assert fixture_mix["total_mix_cost_pkr"] == sum(stop["subtotal_pkr"] for stop in fixture_mix["stops"])

    app = create_app()
    app.state.settings = replace(app.state.settings, groq_api_key=None)
    with TestClient(app) as client:
        response = client.post("/api/v1/plan", json={
            "budget_pkr": 5000,
            "days": 1,
            "headcount": 2,
            "meals_per_day": 2,
            "zone_id": "G_SECTORS",
        })
    assert response.status_code == 200
    body = response.json()
    assert body["best_value_mix"] is not None
    assert set(body["best_value_mix"]) == {
        "total_mix_cost_pkr", "savings_vs_best_single_store_pkr", "is_complete", "unpriced_items", "stops",
    }
    assert body["best_value_mix"]["stops"]

    schedule = [{
        "day": day["day"],
        "meals": [{"slot": meal["slot"], "recipe_id": meal["recipe_id"]} for meal in day["meals"]],
    } for day in body["meal_plan"]["schedule"]]
    recalculated = client.post("/api/v1/recalculate", json={
        "budget_pkr": body["budget_pkr"],
        "headcount": body["headcount"],
        "meals_per_day": body["meals_per_day"],
        "zone_id": body["resolved_zone"]["zone_id"],
        "excluded_sku_ids": [row["sku_id"] for row in body["effective_excluded_skus"]],
        "dietary_conditions": body["dietary_conditions"],
        "schedule": schedule,
    })
    assert recalculated.status_code == 200
    assert recalculated.json()["best_value_mix"] is not None
    assert len(requests) == 2
