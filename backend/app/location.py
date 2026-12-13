"""Resolve a manually selected zone or GPS coordinates to an Islamabad zone."""

from __future__ import annotations

import json
import os
import re
from functools import lru_cache
from math import asin, cos, radians, sin, sqrt
from pathlib import Path
from typing import Any

import httpx

GEOAPIFY_URL = "https://api.geoapify.com/v2/places"
GEOAPIFY_GEOCODE_URL = "https://api.geoapify.com/v1/geocode/search"
NEARBY_STORE_RADIUS_KM = 3.0
NEARBY_STORE_RADIUS_METERS = int(NEARBY_STORE_RADIUS_KM * 1000)
ISLAMABAD_PLACE_ID = (
    "51245c6d6ac54c524059338573b279d24040f00101f9017276050000000000"
    "c0020a92031b49736c616d61626164204361706974616c205465727269746f7279"
)
_GEOAPIFY_CACHE: dict[tuple[float, float], list[dict[str, Any]]] = {}
_NON_RETAIL_FOOD_CATEGORIES = {
    "bakery", "cafe", "restaurant", "fast_food", "bar", "pub", "drinks", "catering",
    "coffee", "tea", "food_court", "food_truck", "ice_cream", "confectionery",
}
_NON_GROCERY_NAME_TERMS = (
    "juice", "smoothie", "milkshake", "shake", "cafe", "coffee shop", "restaurant", "eatery",
    "bakery", "ice cream", "dessert", "tea stall", "food point",
)
_LOCAL_STORE_NAME_TERMS = (
    "general store", "grocery store", "grocery", "grocer", "karyana", "kiryana", "kirana",
    "cash and carry", "cash n carry", "cash carry", "mini mart", "local mart", "mart",
)
_SUPERMARKET_NAME_TERMS = (
    "imtiaz", "metro", "al fatah", "alfatah", "save mart", "carrefour", "greenvalley", "green valley",
)


def haversine_distance_km(lat_a: float, lng_a: float, lat_b: float, lng_b: float) -> float:
    earth_radius_km = 6371.0088
    d_lat = radians(lat_b - lat_a)
    d_lng = radians(lng_b - lng_a)
    haversine = sin(d_lat / 2) ** 2 + cos(radians(lat_a)) * cos(radians(lat_b)) * sin(d_lng / 2) ** 2
    return earth_radius_km * 2 * asin(sqrt(haversine))


def _distance_km(lat_a: float, lng_a: float, lat_b: float, lng_b: float) -> float:
    """Backward-compatible internal alias for zone resolution."""
    return haversine_distance_km(lat_a, lng_a, lat_b, lng_b)


def resolve_zone(
    zones: dict[str, Any],
    *,
    zone_id: str | None,
    lat: float | None = None,
    lng: float | None = None,
) -> tuple[dict[str, Any], str]:
    """Return (zone, matched_by), preferring valid GPS coordinates when supplied."""
    if lat is not None and lng is not None:
        closest = min(
            zones.values(),
            key=lambda zone: _distance_km(lat, lng, zone["center"]["lat"], zone["center"]["lng"]),
        )
        return closest, "gps_nearest"

    selected = zones.get(zone_id or "")
    if selected is None:
        selected = zones["G_SECTORS"]
    return selected, "manual"


def search_islamabad_locations(query: str) -> list[dict[str, Any]]:
    """Find selectable places inside Islamabad Capital Territory via Geoapify."""
    normalized_query = " ".join(query.split())
    if len(normalized_query) < 3:
        return []

    api_key = os.getenv("GEOAPIFY_API_KEY", "").strip()
    if not api_key:
        return []

    search_text = normalized_query
    if "islamabad" not in normalized_query.casefold():
        search_text = f"{normalized_query}, Islamabad"
    params = {
        "text": search_text,
        "filter": f"place:{ISLAMABAD_PLACE_ID}",
        "format": "json",
        "limit": 8,
        "apiKey": api_key,
    }
    try:
        response = httpx.get(GEOAPIFY_GEOCODE_URL, params=params, timeout=6.0)
        response.raise_for_status()
        results = response.json().get("results", [])
    except (httpx.HTTPError, ValueError, TypeError, AttributeError):
        return []

    if not isinstance(results, list):
        return []

    query_tokens = {
        token for token in re.findall(r"[a-z0-9]+", normalized_query.casefold())
        if token not in {"is", "islamabad", "capital", "territory", "pakistan", "pk", "sector"}
    }
    locations: list[dict[str, Any]] = []
    seen: set[tuple[str, float, float]] = set()
    for result in results:
        if not isinstance(result, dict):
            continue
        if str(result.get("state", "")).strip().casefold() != "islamabad capital territory":
            continue
        if str(result.get("country_code", "")).strip().casefold() != "pk":
            continue
        try:
            lat = float(result["lat"])
            lng = float(result["lon"])
        except (KeyError, TypeError, ValueError):
            continue
        if not (-90 <= lat <= 90 and -180 <= lng <= 180):
            continue
        label = str(result.get("formatted") or result.get("name") or "").strip()
        if not label:
            continue
        result_name = str(result.get("name") or "").strip()
        searchable_text = " ".join((label, result_name)).casefold()
        result_tokens = set(re.findall(r"[a-z0-9]+", searchable_text))
        if query_tokens and not query_tokens.issubset(result_tokens):
            continue
        if result_name and result_name.casefold() not in label.casefold():
            label = f"{result_name}, {label}"
        key = (label.casefold(), lat, lng)
        if key in seen:
            continue
        seen.add(key)
        locations.append({"label": label, "lat": lat, "lng": lng})
    return locations


@lru_cache(maxsize=1)
def _islamabad_boundary_geometry() -> dict[str, Any]:
    boundary_path = Path(__file__).resolve().parents[1] / "data" / "islamabad_boundary.geojson"
    payload = json.loads(boundary_path.read_text(encoding="utf-8"))
    feature = payload["features"][0]
    geometry = feature["geometry"]
    if geometry.get("type") not in {"Polygon", "MultiPolygon"}:
        raise ValueError("Islamabad boundary data must contain a Polygon or MultiPolygon")
    return geometry


def _point_on_segment(lng: float, lat: float, start: list[float], end: list[float]) -> bool:
    x1, y1 = float(start[0]), float(start[1])
    x2, y2 = float(end[0]), float(end[1])
    cross = (lat - y1) * (x2 - x1) - (lng - x1) * (y2 - y1)
    if abs(cross) > 1e-10:
        return False
    return (
        min(x1, x2) - 1e-10 <= lng <= max(x1, x2) + 1e-10
        and min(y1, y2) - 1e-10 <= lat <= max(y1, y2) + 1e-10
    )


def _point_in_ring(lng: float, lat: float, ring: list[list[float]]) -> bool:
    inside = False
    previous = ring[-1]
    for current in ring:
        if _point_on_segment(lng, lat, previous, current):
            return True
        x1, y1 = float(previous[0]), float(previous[1])
        x2, y2 = float(current[0]), float(current[1])
        if (y1 > lat) != (y2 > lat):
            crossing_lng = (x2 - x1) * (lat - y1) / (y2 - y1) + x1
            if lng < crossing_lng:
                inside = not inside
        previous = current
    return inside


def is_within_islamabad_boundary(lat: float, lng: float) -> bool:
    """Check coordinates against Geoapify's original ICT administrative boundary."""
    geometry = _islamabad_boundary_geometry()
    polygons = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
    for rings in polygons:
        if not rings or not _point_in_ring(lng, lat, rings[0]):
            continue
        if any(_point_in_ring(lng, lat, hole) for hole in rings[1:]):
            continue
        return True
    return False


def _normalized_place_name(name: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", name.casefold()))


def _has_name_term(normalized_name: str, terms: tuple[str, ...]) -> bool:
    padded_name = f" {normalized_name} "
    return any(f" {term} " in padded_name for term in terms)


def _channel_for_name(
    name: str,
    *,
    feature_categories: list[str] | None = None,
) -> str | None:
    normalized = _normalized_place_name(name)
    if _has_name_term(normalized, _NON_GROCERY_NAME_TERMS):
        return None
    if _has_name_term(normalized, ("utility store", "usc")):
        # USC rates remain pricing references; closed outlets are never recommended.
        return None
    if _has_name_term(normalized, _SUPERMARKET_NAME_TERMS):
        return "supermarket"

    # Specific local-retailer names outrank a broad provider category. For example,
    # a locally named cash-and-carry should stay in the neighborhood-shop channel.
    if _has_name_term(normalized, _LOCAL_STORE_NAME_TERMS):
        return "local_karyana"

    categories = {str(category).casefold() for category in (feature_categories or [])}
    if any(
        category == "commercial.supermarket" or category.startswith("commercial.supermarket.")
        for category in categories
    ) or _has_name_term(normalized, ("supermarket", "super market")):
        return "supermarket"
    if any(
        category == "commercial.convenience" or category.startswith("commercial.convenience.")
        for category in categories
    ):
        return "local_karyana"
    return None


def _supermarket_store_id(name: str, stores: dict[str, Any]) -> str:
    normalized = name.casefold()
    aliases = {
        "imtiaz": ("imtiaz",),
        "metro": ("metro",),
        "alfatah": ("al-fatah", "al fatah", "alfatah"),
        "save mart": ("save mart",),
        "carrefour": ("carrefour",),
        "greenvalley": ("greenvalley", "green valley"),
    }
    preferred = next((store_id for store_id, terms in aliases.items() if any(term in normalized for term in terms)), None)
    if preferred in stores:
        return preferred
    for store_id, store in stores.items():
        if store_id == "usc_local_market":
            continue
        store_name = str(store.get("name_en", "")).casefold()
        if store_id.casefold() in normalized or (store_name and store_name.casefold() in normalized):
            return store_id
    return "imtiaz" if "imtiaz" in stores else next(iter(stores))


def _normalize_geoapify_features(
    payload: dict[str, Any], stores: dict[str, Any], *, categories: str = "",
) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for feature in payload.get("features", []):
        properties = feature.get("properties") or {}
        geometry = feature.get("geometry") or {}
        coordinates = geometry.get("coordinates") or []
        raw_lat = properties.get("lat")
        raw_lng = properties.get("lon", properties.get("lng"))
        if len(coordinates) >= 2:
            raw_lng = coordinates[0] if raw_lng is None else raw_lng
            raw_lat = coordinates[1] if raw_lat is None else raw_lat
        try:
            lat = float(raw_lat)
            lng = float(raw_lng)
        except (IndexError, TypeError, ValueError):
            continue
        name = str(properties.get("name") or properties.get("address_line1") or properties.get("formatted") or "Nearby shop")
        feature_categories = properties.get("categories") or []
        if not isinstance(feature_categories, list):
            feature_categories = [str(feature_categories)]
        channel = _channel_for_name(
            name,
            feature_categories=[str(category) for category in feature_categories],
        )
        if channel is None:
            continue
        if channel == "local_karyana" and any(
            str(category).rsplit(".", 1)[-1].casefold() in _NON_RETAIL_FOOD_CATEGORIES
            for category in feature_categories
        ):
            continue
        normalized.append({
            "channel": channel,
            "name": name,
            "address": str(properties.get("address_line2") or properties.get("formatted") or properties.get("address_line1") or name),
            "lat": lat,
            "lng": lng,
            "store_id": _supermarket_store_id(name, stores) if channel == "supermarket" else None,
        })
    return normalized


def discover_nearby_stores(
    *,
    zones: dict[str, Any],
    zone_id: str,
    stores: dict[str, Any],
    lat: float | None = None,
    lng: float | None = None,
) -> list[dict[str, Any]]:
    """Query Geoapify once per rounded 0.01-degree cell and choose the closest POI per channel."""
    if lat is None or lng is None:
        zone = zones.get(zone_id) or zones.get("G_SECTORS")
        if zone is None:
            return []
        lat = float(zone["center"]["lat"])
        lng = float(zone["center"]["lng"])

    cache_key = (round(float(lat), 2), round(float(lng), 2))
    pois = _GEOAPIFY_CACHE.get(cache_key)
    if pois is None:
        api_key = os.getenv("GEOAPIFY_API_KEY", "").strip()
        if not api_key:
            return []
        pois = []
        cacheable = True
        for categories in (
            "commercial.supermarket",
            "commercial.convenience,commercial.food_and_drink",
        ):
            params = {
                "categories": categories,
                "filter": f"circle:{lng},{lat},{NEARBY_STORE_RADIUS_METERS}",
                "bias": f"proximity:{lng},{lat}",
                "limit": 25,
                "apiKey": api_key,
            }
            try:
                response = httpx.get(GEOAPIFY_URL, params=params, timeout=6.0)
                response.raise_for_status()
                payload = response.json()
                if not isinstance(payload, dict):
                    cacheable = False
                    continue
                pois.extend(_normalize_geoapify_features(payload, stores, categories=categories))
            except (httpx.HTTPError, ValueError, TypeError, AttributeError):
                cacheable = False
        if cacheable:
            _GEOAPIFY_CACHE[cache_key] = pois

    closest_by_channel: dict[str, dict[str, Any]] = {}
    for poi in pois:
        exact_distance = haversine_distance_km(lat, lng, poi["lat"], poi["lng"])
        if exact_distance > NEARBY_STORE_RADIUS_KM:
            continue
        if not is_within_islamabad_boundary(poi["lat"], poi["lng"]):
            continue
        distance = round(exact_distance, 1)
        row = {
            **poi,
            "distance_km": distance,
            "_distance_exact_km": exact_distance,
            "maps_url": f"https://www.google.com/maps/search/?api=1&query={poi['lat']},{poi['lng']}",
        }
        current = closest_by_channel.get(poi["channel"])
        if current is None or exact_distance < current["_distance_exact_km"]:
            closest_by_channel[poi["channel"]] = row
    return [closest_by_channel[channel] for channel in ("local_karyana", "supermarket") if channel in closest_by_channel]
