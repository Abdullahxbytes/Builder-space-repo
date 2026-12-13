"""Split a meal-plan cart across the closest discovered Geoapify shops."""

from __future__ import annotations

from typing import Any

from app.pricing_engine import aggregate_requirements, select_optimal_packs

REFERENCE_RATE_SOURCES = (("usc", "usc_listing_reference"), ("pbs", "pbs_spi_survey"))
CHANNEL_ORDER = ("local_karyana", "supermarket")


def _government_pack_options(
    catalogs: dict[str, Any], source_name: str, price_source: str, sku_id: str,
) -> list[dict[str, Any]]:
    rates = catalogs.get("gov_rates", {}).get("sources", {}).get(source_name, {}).get("rates", [])
    return [
        {
            "pack_size": rate["pack_size"],
            "price_pkr": int(round(rate["price_pkr"])),
            "label": rate.get("label") or f"{rate['pack_size']} reference pack",
            "price_source": price_source,
        }
        for rate in rates
        if rate.get("sku_id") == sku_id and rate.get("pack_size", 0) > 0 and rate.get("price_pkr", 0) > 0
    ]


def _channel_pack_options(
    catalogs: dict[str, Any], poi: dict[str, Any], sku_id: str,
) -> list[tuple[list[dict[str, Any]], str]]:
    channel = poi["channel"]
    if channel == "local_karyana":
        return [
            (packs, price_source)
            for source_name, price_source in REFERENCE_RATE_SOURCES
            if (packs := _government_pack_options(catalogs, source_name, price_source, sku_id))
        ]

    store_id = poi.get("store_id") or "imtiaz"
    store = catalogs["stores"].get(store_id) or catalogs["stores"].get("imtiaz")
    if store is None:
        return []
    listing = store.get("products", {}).get(sku_id, {})
    packs = listing.get("packs", [])
    return [(packs, store.get("price_basis", "store_estimate"))] if packs else []


def _quote_channel_item(
    *, sku_id: str, required_qty: float, poi: dict[str, Any], catalogs: dict[str, Any],
) -> dict[str, Any] | None:
    sku = catalogs["skus"][sku_id]
    quotes = []
    for packs, price_source in _channel_pack_options(catalogs, poi, sku_id):
        try:
            selection = select_optimal_packs(required_qty, packs)
        except (KeyError, TypeError, ValueError):
            continue
        if not selection["packs"]:
            continue
        selected_packs = [{
            **row,
            "price_source": row.get("price_source", price_source),
        } for row in selection["packs"]]
        quotes.append({
            "sku_id": sku_id,
            "name_en": sku["name_en"],
            "name_ur": sku["name_ur"],
            "required_qty": round(required_qty, 2),
            "unit": sku["unit"],
            "selected_qty": selection["selected_qty"],
            "pack_label": " + ".join(f"{pack['label']} x{pack['packs_count']}" for pack in selected_packs),
            "packs": selected_packs,
            "line_total_pkr": selection["line_total_pkr"],
            "tolerance_applied": selection["tolerance_applied"],
            "price_source": price_source,
        })
    return min(quotes, key=lambda item: item["line_total_pkr"]) if quotes else None


def compute_best_value_mix(
    *,
    schedule: list[dict[str, Any]],
    budget_pkr: int,
    headcount: int,
    meals_per_day: int,
    zone_id: str,
    excluded_sku_ids: set[str],
    catalogs: dict[str, Any],
    stores_ranked: list[dict[str, Any]],
    nearby_stores: list[dict[str, Any]],
    dietary_conditions: list[str] | tuple[str, ...] | set[str] = (),
) -> dict[str, Any] | None:
    """Assign every required SKU to the cheapest nearby channel, then distance."""
    del budget_pkr, zone_id  # The first ranked store quote is the requested savings baseline.
    if not nearby_stores or not stores_ranked:
        return None

    requirements = aggregate_requirements(
        schedule=schedule,
        headcount=headcount,
        meals_per_day=meals_per_day,
        recipes=catalogs["recipes"],
        dietary_conditions=dietary_conditions,
    )
    discovered = {poi["channel"]: poi for poi in nearby_stores}
    assigned: dict[str, list[dict[str, Any]]] = {channel: [] for channel in CHANNEL_ORDER}
    unpriced_items: list[dict[str, Any]] = []

    for sku_id, required_qty in sorted(requirements.items()):
        if sku_id in excluded_sku_ids or required_qty <= 0:
            continue
        candidates = []
        for channel in CHANNEL_ORDER:
            poi = discovered.get(channel)
            if poi is None:
                continue
            item = _quote_channel_item(
                sku_id=sku_id,
                required_qty=required_qty,
                poi=poi,
                catalogs=catalogs,
            )
            if item is not None:
                candidates.append((item["line_total_pkr"], poi.get("_distance_exact_km", poi["distance_km"]), channel, item))
        if not candidates:
            sku = catalogs["skus"][sku_id]
            unpriced_items.append({
                "sku_id": sku_id,
                "name_en": sku["name_en"],
                "name_ur": sku["name_ur"],
            })
            continue
        _, _, selected_channel, selected_item = min(candidates, key=lambda candidate: (candidate[0], candidate[1]))
        assigned[selected_channel].append(selected_item)

    stops = []
    for channel in CHANNEL_ORDER:
        items = assigned[channel]
        if not items:
            continue
        poi = discovered.get(channel)
        if poi is None:
            continue
        subtotal = sum(item["line_total_pkr"] for item in items)
        stops.append({
            "channel": channel,
            "name": poi["name"],
            "address": poi["address"],
            "distance_km": poi["distance_km"],
            "maps_url": poi["maps_url"],
            "subtotal_pkr": subtotal,
            "items": items,
        })

    complete = not unpriced_items
    total_mix_cost = sum(stop["subtotal_pkr"] for stop in stops)
    return {
        "total_mix_cost_pkr": total_mix_cost if complete else None,
        "savings_vs_best_single_store_pkr": (
            stores_ranked[0]["total_cost_pkr"] - total_mix_cost if complete else None
        ),
        "is_complete": complete,
        "unpriced_items": unpriced_items,
        "stops": stops,
    }
