"""Load and validate the curated JSON catalogs used by the in-memory engine."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
REQUIRED_RECIPE_IDS = {
    "daal_channa", "daal_masoor", "daal_mash", "aloo_mutter", "aloo_palak",
    "kadhi_pakora", "white_chanay", "anda_chana", "aloo_anday", "chicken_pulao",
    "aloo_chicken", "chicken_karahi", "chicken_qorma", "chicken_handi", "chicken_nihari",
}
REQUIRED_BREAKFAST_SKU_IDS = {
    "eggs", "atta_wheat", "tea_leaves", "milk_pack", "sugar", "cooking_oil",
}
REQUIRED_STORE_IDS = {"imtiaz", "metro", "alfatah", "kravemart", "pandamart"}
GOVERNMENT_STORE_ID = "usc_local_market"
REQUIRED_ZONE_IDS = {"F_SECTORS", "G_SECTORS", "I_SECTORS", "E_SECTORS", "BLUE_AREA", "DHA_BAHRIA"}
VALID_UNITS = {"g", "ml", "pcs"}


def _read_json(filename: str) -> Any:
    path = DATA_DIR / filename
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise RuntimeError(f"Required catalog is missing: {path}") from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Catalog {path.name} is invalid JSON at line {exc.lineno}: {exc.msg}") from exc


def _index_unique(rows: list[dict[str, Any]], key: str, source: str) -> dict[str, dict[str, Any]]:
    indexed: dict[str, dict[str, Any]] = {}
    for row in rows:
        value = row.get(key)
        if not isinstance(value, str) or not value:
            raise RuntimeError(f"Every entry in {source} must have a non-empty {key}")
        if value in indexed:
            raise RuntimeError(f"Duplicate {key} {value!r} in {source}")
        indexed[value] = row
    return indexed


def _validate_catalogs(
    recipes: dict[str, dict[str, Any]],
    skus: dict[str, dict[str, Any]],
    stores: dict[str, dict[str, Any]],
    zones: dict[str, dict[str, Any]],
) -> None:
    if set(recipes) != REQUIRED_RECIPE_IDS:
        missing, extra = REQUIRED_RECIPE_IDS - set(recipes), set(recipes) - REQUIRED_RECIPE_IDS
        raise RuntimeError(f"Recipe catalog mismatch; missing={sorted(missing)}, extra={sorted(extra)}")
    if set(stores) != REQUIRED_STORE_IDS:
        missing, extra = REQUIRED_STORE_IDS - set(stores), set(stores) - REQUIRED_STORE_IDS
        raise RuntimeError(f"Store catalog mismatch; missing={sorted(missing)}, extra={sorted(extra)}")
    if set(zones) != REQUIRED_ZONE_IDS:
        missing, extra = REQUIRED_ZONE_IDS - set(zones), set(zones) - REQUIRED_ZONE_IDS
        raise RuntimeError(f"Zone catalog mismatch; missing={sorted(missing)}, extra={sorted(extra)}")
    if len(skus) < 30:
        raise RuntimeError(f"SKU catalog must contain at least 30 entries, found {len(skus)}")
    missing_breakfast_skus = REQUIRED_BREAKFAST_SKU_IDS - set(skus)
    if missing_breakfast_skus:
        raise RuntimeError(f"Breakfast staples reference missing SKUs: {sorted(missing_breakfast_skus)}")

    for sku_id, sku in skus.items():
        if sku.get("unit") not in VALID_UNITS:
            raise RuntimeError(f"SKU {sku_id} has unsupported unit {sku.get('unit')!r}")
        for locale_key in ("name_en", "name_ur"):
            if not sku.get(locale_key):
                raise RuntimeError(f"SKU {sku_id} is missing {locale_key}")

    for recipe_id, recipe in recipes.items():
        for locale_key in ("name_en", "name_ur"):
            if not recipe.get(locale_key):
                raise RuntimeError(f"Recipe {recipe_id} is missing {locale_key}")
        if recipe.get("tier") not in {"economy", "mid", "treat"}:
            raise RuntimeError(f"Recipe {recipe_id} has invalid tier")
        if not recipe.get("ingredients"):
            raise RuntimeError(f"Recipe {recipe_id} has no ingredients")
        for ingredient in recipe["ingredients"]:
            sku_id = ingredient.get("sku_id")
            if sku_id not in skus:
                raise RuntimeError(f"Recipe {recipe_id} references missing sku_id {sku_id!r}")
            if ingredient.get("unit") != skus[sku_id]["unit"]:
                raise RuntimeError(f"Recipe {recipe_id} unit does not match SKU {sku_id}")
            quantity = ingredient.get("quantity_per_serving")
            if not isinstance(quantity, (int, float)) or quantity <= 0:
                raise RuntimeError(f"Recipe {recipe_id} has invalid quantity for {sku_id}")

    for store_id, store in stores.items():
        for locale_key in ("name_en", "name_ur", "store_url"):
            if not store.get(locale_key):
                raise RuntimeError(f"Store {store_id} is missing {locale_key}")
        products = store.get("products", {})
        if set(products) != set(skus):
            missing = sorted(set(skus) - set(products))
            extra = sorted(set(products) - set(skus))
            raise RuntimeError(f"Store {store_id} catalog mismatch; missing={missing}, extra={extra}")
        if set(store.get("zone_fees", {})) != REQUIRED_ZONE_IDS:
            raise RuntimeError(f"Store {store_id} must define fees for all six Islamabad zones")
        if not isinstance(store.get("free_delivery_threshold_pkr"), int) or store["free_delivery_threshold_pkr"] < 0:
            raise RuntimeError(f"Store {store_id} has invalid free-delivery threshold")
        if not isinstance(store.get("estimated_delivery_mins"), int) or store["estimated_delivery_mins"] < 0:
            raise RuntimeError(f"Store {store_id} has invalid estimated delivery time")
        if any(not isinstance(fee, int) or fee < 0 for fee in store.get("zone_fees", {}).values()):
            raise RuntimeError(f"Store {store_id} has an invalid delivery fee")
        for sku_id, listing in products.items():
            packs = listing.get("packs", [])
            if not packs:
                raise RuntimeError(f"Store {store_id} has no retail packs for {sku_id}")
            for pack in packs:
                if not isinstance(pack.get("pack_size"), int) or pack["pack_size"] <= 0:
                    raise RuntimeError(f"Store {store_id}/{sku_id} has invalid pack_size")
                if not isinstance(pack.get("price_pkr"), int) or pack["price_pkr"] <= 0:
                    raise RuntimeError(f"Store {store_id}/{sku_id} has invalid price_pkr")
                if not pack.get("label"):
                    raise RuntimeError(f"Store {store_id}/{sku_id} has a pack without label")


def _build_government_store(
    *, skus: dict[str, dict[str, Any]], fallback_store: dict[str, Any],
    zones: dict[str, dict[str, Any]], snapshot: dict[str, Any],
) -> dict[str, Any]:
    sources = snapshot.get("sources", {})
    usc_rates = sources.get("usc", {}).get("rates", [])
    pbs_rates = sources.get("pbs", {}).get("rates", [])
    by_sku: dict[str, list[dict[str, Any]]] = {}
    for rate in [*usc_rates, *pbs_rates]:
        sku_id = rate.get("sku_id")
        if sku_id not in skus:
            raise RuntimeError(f"Government rate references unknown SKU {sku_id!r}")
        if rate.get("unit") != skus[sku_id]["unit"]:
            raise RuntimeError(f"Government rate unit does not match SKU {sku_id}")
        if not isinstance(rate.get("pack_size"), int) or rate["pack_size"] <= 0:
            raise RuntimeError(f"Government rate has invalid pack_size for {sku_id}")
        if not isinstance(rate.get("price_pkr"), (int, float)) or rate["price_pkr"] <= 0:
            raise RuntimeError(f"Government rate has invalid price_pkr for {sku_id}")
        by_sku.setdefault(sku_id, []).append(rate)

    products: dict[str, dict[str, Any]] = {}
    dry_staples = {
        "atta_wheat", "cooking_oil", "ghee", "daal_channa", "daal_masoor", "daal_mash",
        "moong_daal", "white_chana", "basmati_rice", "gram_flour", "tea_leaves", "sugar",
        "salt", "red_chili", "turmeric", "cumin", "coriander_powder", "garam_masala",
        "whole_spices",
    }
    for sku_id, sku in skus.items():
        rows = by_sku.get(sku_id, [])
        if rows:
            # Prefer the matching channel for the two main mix categories.
            preferred_source = "usc_listing_reference" if sku_id in dry_staples else "pbs_spi_survey"
            preferred = [rate for rate in rows if rate.get("source") == preferred_source]
            selected_rates = preferred or rows
            packs = [{
                "pack_size": rate["pack_size"],
                "price_pkr": int(round(rate["price_pkr"])),
                "label": rate.get("label") or f"{rate['pack_size']} {sku['unit']} reference pack",
                "price_source": rate.get("source", "government_reference"),
                "source_url": rate.get("source_url"),
                "reference_only": True,
            } for rate in selected_rates]
        else:
            packs = [{
                **pack,
                "price_source": "market_estimate",
                "source_url": fallback_store.get("store_url"),
                "reference_only": True,
            } for pack in fallback_store["products"][sku_id]["packs"]]
        products[sku_id] = {"packs": packs}

    return {
        "store_id": GOVERNMENT_STORE_ID,
        "name_en": "USC + PBS Local Market Benchmark",
        "name_ur": "USC + PBS Local Market Benchmark",
        "store_url": "https://www.pbs.gov.pk/price-statistics/",
        "estimated_delivery_mins": 0,
        "free_delivery_threshold_pkr": 0,
        "zone_fees": {zone_id: 0 for zone_id in zones},
        "price_basis": "government_reference_and_market_estimates",
        "delivery_available": False,
        "purchaseable": False,
        "availability_notice": (
            "Benchmark only. USC retail operations have ceased, PBS SPI prices are survey references, "
            "and unmatched SKUs use illustrative market estimates."
        ),
        "products": products,
    }

    for zone_id, zone in zones.items():
        for locale_key in ("name_en", "name_ur"):
            if not zone.get(locale_key):
                raise RuntimeError(f"Zone {zone_id} is missing {locale_key}")
        center = zone.get("center", {})
        if not isinstance(center.get("lat"), (int, float)) or not isinstance(center.get("lng"), (int, float)):
            raise RuntimeError(f"Zone {zone_id} is missing its GPS center")
        if not zone.get("sectors"):
            raise RuntimeError(f"Zone {zone_id} has no manual sector choices")


def load_catalogs() -> dict[str, Any]:
    """Read all datasets and fail startup if a catalog link is broken."""
    recipes = _index_unique(_read_json("recipes.json"), "recipe_id", "recipes.json")
    skus = _index_unique(_read_json("skus.json"), "sku_id", "skus.json")
    stores = _index_unique(_read_json("stores_islamabad.json"), "store_id", "stores_islamabad.json")
    zones_doc = _read_json("islamabad_zones.json")
    zones = _index_unique(zones_doc.get("zones", []), "zone_id", "islamabad_zones.json")
    _validate_catalogs(recipes, skus, stores, zones)
    gov_snapshot = _read_json("gov_rates_islamabad.json")
    outlets_doc = _read_json("islamabad_outlets.json")
    government_store = _build_government_store(
        skus=skus, fallback_store=stores["imtiaz"], zones=zones, snapshot=gov_snapshot,
    )
    stores[GOVERNMENT_STORE_ID] = government_store
    outlet_list = outlets_doc.get("outlets", [])
    if not isinstance(outlet_list, list):
        raise RuntimeError("islamabad_outlets.json must contain an outlets array")
    outlet_ids: set[str] = set()
    for outlet in outlet_list:
        outlet_id = outlet.get("outlet_id")
        if not isinstance(outlet_id, str) or not outlet_id or outlet_id in outlet_ids:
            raise RuntimeError("Every outlet needs a unique, non-empty outlet_id")
        outlet_ids.add(outlet_id)
        if outlet.get("zone_id") not in zones:
            raise RuntimeError(f"Outlet {outlet_id} references an unknown zone")
        if not isinstance(outlet.get("lat"), (int, float)) or not -90 <= outlet["lat"] <= 90:
            raise RuntimeError(f"Outlet {outlet_id} has an invalid latitude")
        if not isinstance(outlet.get("lng"), (int, float)) or not -180 <= outlet["lng"] <= 180:
            raise RuntimeError(f"Outlet {outlet_id} has an invalid longitude")
        for locale_key in ("name_en", "name_ur", "coordinate_basis"):
            if not outlet.get(locale_key):
                raise RuntimeError(f"Outlet {outlet_id} is missing {locale_key}")
    return {
        "recipes": recipes,
        "recipe_list": list(recipes.values()),
        "skus": skus,
        "sku_list": list(skus.values()),
        "stores": stores,
        "store_list": list(stores.values()),
        "zones": zones,
        "zone_list": list(zones.values()),
        "gov_rates": gov_snapshot,
        "gov_rates_meta": {
            "last_synced_at": gov_snapshot.get("last_synced_at"),
            "usc_status": gov_snapshot.get("sources", {}).get("usc", {}).get("status", "unavailable"),
            "usc_last_success_at": gov_snapshot.get("sources", {}).get("usc", {}).get("last_success_at"),
            "usc_rates_count": len(gov_snapshot.get("sources", {}).get("usc", {}).get("rates", [])),
            "pbs_status": gov_snapshot.get("sources", {}).get("pbs", {}).get("status", "unavailable"),
            "pbs_week_ended_on": gov_snapshot.get("sources", {}).get("pbs", {}).get("week_ended_on"),
            "pbs_last_success_at": gov_snapshot.get("sources", {}).get("pbs", {}).get("last_success_at"),
            "pbs_rates_count": len(gov_snapshot.get("sources", {}).get("pbs", {}).get("rates", [])),
            "notice_en": "USC retail operations have ceased; PBS weekly SPI prices are survey references, not shop prices.",
            "notice_ur": "USC ki retail operations band ho chuki hain; PBS ke haftawar rates survey references hain, dukaan ke live rates nahin.",
        },
        "outlets": outlet_list,
        "outlet_coordinate_notice": outlets_doc.get("coordinate_notice", "Outlet coordinates are approximate."),
        "default_zone_id": zones_doc.get("default_zone_id", "G_SECTORS"),
    }
