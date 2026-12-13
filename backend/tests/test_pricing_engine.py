from app.data_loader import load_catalogs
from app.pricing_engine import quote_all_stores, select_optimal_packs
from app.fallback_service import parse_pantry_text, repair_schedule, select_fallback_schedule
from app.location import resolve_zone


OIL_PACKS = [
    {"pack_size": 500, "price_pkr": 285, "label": "500 ml pouch"},
    {"pack_size": 1000, "price_pkr": 550, "label": "1 L bottle"},
]


def test_oil_pack_tolerance_boundaries():
    assert select_optimal_packs(300, OIL_PACKS)["selected_qty"] == 500

    for required in (550, 570):
        result = select_optimal_packs(required, OIL_PACKS)
        assert result["selected_qty"] == 500
        assert result["tolerance_applied"] is True

    for required in (650, 700, 576):
        result = select_optimal_packs(required, OIL_PACKS)
        assert result["selected_qty"] == 1000
        assert result["tolerance_applied"] is False


def test_pack_combinations_and_cost_tie_breaking():
    packs = [
        {"pack_size": 500, "price_pkr": 100, "label": "500 g"},
        {"pack_size": 1000, "price_pkr": 175, "label": "1 kg"},
    ]
    result = select_optimal_packs(1200, packs)
    assert result["selected_qty"] == 1500
    assert sum(row["packs_count"] * row["pack_size"] for row in result["packs"]) == 1500


def test_large_multi_pack_quantity_stays_within_tolerance():
    result = select_optimal_packs(1600, OIL_PACKS)
    assert result["selected_qty"] == 1500
    assert result["selected_qty"] >= 1600 / 1.15
    assert result["tolerance_applied"] is True
    assert sum(row["pack_size"] * row["packs_count"] for row in result["packs"]) == 1500
    assert sum(row["line_total_pkr"] for row in result["packs"]) == result["line_total_pkr"]


def test_breakfast_staples_scale_by_days_and_people():
    catalogs = load_catalogs()
    schedule = select_fallback_schedule(
        days=2, meals_per_day=3, headcount=3, budget_pkr=5000,
        recipes=catalogs["recipes"],
    )
    ranked = quote_all_stores(
        schedule=schedule, budget_pkr=5000, headcount=3, meals_per_day=3,
        zone_id="G_SECTORS", excluded_sku_ids=set(), catalogs=catalogs,
    )
    eggs = next(item for item in ranked[0]["items"] if item["sku_id"] == "eggs")
    assert eggs["required_qty"] >= 6


def test_gps_resolution_and_pantry_keyword_fallback():
    catalogs = load_catalogs()
    zone, matched_by = resolve_zone(
        catalogs["zones"], zone_id=None, lat=33.729, lng=73.075,
    )
    assert zone["zone_id"] == "F_SECTORS"
    assert matched_by == "gps_nearest"
    assert parse_pantry_text("ghar mein 5kg atta aur basic masalay hain", set(catalogs["skus"])) >= {
        "atta_wheat", "salt", "red_chili", "turmeric", "cumin", "coriander_powder", "garam_masala",
    }


def test_invalid_model_schedule_is_repaired_to_all_days_and_slots():
    catalogs = load_catalogs()
    schedule, repaired = repair_schedule(
        [{"day": 1, "meals": [{"slot": "lunch", "recipe_id": "hallucinated_recipe"}]}],
        days=2, meals_per_day=3, headcount=2, budget_pkr=4000,
        recipes=catalogs["recipes"],
    )
    assert repaired is True
    assert [row["day"] for row in schedule] == [1, 2]
    assert all([meal["slot"] for meal in row["meals"]] == ["breakfast", "lunch", "dinner"] for row in schedule)
    assert all(meal["recipe_id"] in catalogs["recipes"] or meal["recipe_id"] == "breakfast_staples"
               for row in schedule for meal in row["meals"])


def test_store_catalog_completeness_and_delivery_math():
    catalogs = load_catalogs()
    schedule = select_fallback_schedule(
        days=2, meals_per_day=2, headcount=3, budget_pkr=8000,
        recipes=catalogs["recipes"],
    )
    saw_paid_delivery = False
    for zone_id in catalogs["zones"]:
        ranked = quote_all_stores(
            schedule=schedule, budget_pkr=8000, headcount=3, meals_per_day=2,
            zone_id=zone_id, excluded_sku_ids=set(), catalogs=catalogs,
        )
        assert len(ranked) == 5
        assert [row["rank"] for row in ranked] == [1, 2, 3, 4, 5]
        assert ranked == sorted(ranked, key=lambda row: (row["total_cost_pkr"], row["estimated_delivery_mins"]))
        for row in ranked:
            assert row["total_cost_pkr"] == row["items_subtotal_pkr"] + row["delivery_fee_pkr"]
            store = catalogs["stores"][row["store_id"]]
            threshold = store["free_delivery_threshold_pkr"]
            expected_fee = 0 if row["items_subtotal_pkr"] >= threshold else store["zone_fees"][zone_id]
            assert row["delivery_fee_pkr"] == expected_fee
            saw_paid_delivery |= expected_fee > 0
            assert set(store["products"]) == set(catalogs["skus"])
            assert store["zone_fees"].keys() == catalogs["zones"].keys()
            assert all(listing["packs"] for listing in store["products"].values())
    assert saw_paid_delivery

    large_schedule = select_fallback_schedule(
        days=14, meals_per_day=3, headcount=15, budget_pkr=8000,
        recipes=catalogs["recipes"],
    )
    large_quotes = quote_all_stores(
        schedule=large_schedule, budget_pkr=8000, headcount=15, meals_per_day=3,
        zone_id="G_SECTORS", excluded_sku_ids=set(), catalogs=catalogs,
    )
    assert all(
        row["items_subtotal_pkr"] >= catalogs["stores"][row["store_id"]]["free_delivery_threshold_pkr"]
        and row["delivery_fee_pkr"] == 0
        for row in large_quotes
    )
