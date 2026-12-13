# RationSmart API Contract

**Reviewed:** 2026-12-13. This contract follows `backend/app/schemas.py` and `backend/app/routers/plan.py`. Paths use the `/api/v1` prefix. Request/response keys use `snake_case`; quantities use `g`, `ml`, or `pcs`; prices are PKR integers unless noted.

Local base URL: `http://127.0.0.1:8000/api/v1`. Vite proxies `/api/v1` to port 8000. Request models reject unknown fields.

## Routes

| Method | Path | Behavior |
| --- | --- | --- |
| GET | `/health` | HTTP 200: `{ "status": "ok" }`. |
| GET | `/meta` | Dish, pantry, zone, slot, and dietary metadata. |
| GET | `/locations/search?query=...` | Geoapify place suggestions. |
| POST | `/plan` | Meal plan, five retailer estimates, optional nearby mix and Bachat advice. |
| POST | `/recalculate` | Reprices a supplied schedule without meal-curation AI. |

`GET /meta` returns `dish_catalog[{recipe_id,name_en,name_ur,tier}]`, `pantry_staples[{sku_id,name_en,name_ur}]`, `zones[{zone_id,name_en,name_ur,sectors}]`, `slots_per_day`, and `dietary_options[{condition_id,name_en,name_ur}]`. There are 15 dishes, 33 SKUs, six broad zone groups, and nine dietary options.

## Location search

`query` must contain 3-120 characters. With `GEOAPIFY_API_KEY`, the backend uses Geoapify's Islamabad Capital Territory place filter and keeps results whose provider state/country metadata identifies Islamabad, Pakistan. Suggestions are not separately checked against the bundled boundary polygon. Response is `{ locations: [{ label, lat, lng }] }`. Missing key, provider/network/JSON error, or no match returns an empty `locations` array. There is no static address fallback.

## `POST /plan` request

| Field | Type | Constraints/default |
| --- | --- | --- |
| `budget_pkr` | integer | Required, >= 500 |
| `days` | integer | Required, 1-14 |
| `headcount` | integer | Required, 1-15 |
| `meals_per_day` | integer | Required, 2 or 3 |
| `zone_id` | zone ID or null | Defaults to `G_SECTORS`; choose another zone when not using GPS and selecting a different area |
| `lat`, `lng` | number or null | Optional pair; latitude -90..90, longitude -180..180 |
| `location_label` | string or null | Optional, max 160 characters |
| `preferences_text` | string | Optional, max 1,000 characters |
| `dietary_conditions` | condition ID array | Optional, defaults empty, max 9 |
| `excluded_sku_ids` | string array | Optional, defaults empty, max 33 known IDs |
| `pantry_text` | string | Optional, max 1,000 characters |
| `already_at_home_text` | string | Optional compatibility field, max 1,000 characters; combined with `pantry_text` |

Coordinates take precedence over the manual zone and must be inside the bundled ICT boundary. Without GPS, the zone center is used for nearby discovery. Supported condition phrases in English/Roman Urdu `preferences_text` are normalized into the effective condition list. Three-meal plans include `breakfast_staples` and deterministic breakfast quantities.

## `POST /recalculate` request

`dietary_conditions` and `schedule` are required; send an empty condition array when no restriction applies. `zone_id` defaults to `G_SECTORS` and `excluded_sku_ids` defaults to empty. Required fields are `budget_pkr` (>=500), `headcount` (1-15), `meals_per_day` (2 or 3), `dietary_conditions`, and `schedule` (1-14 day rows). Optional fields: `zone_id`, `excluded_sku_ids`, paired `lat`/`lng`, and `location_label`.

Schedule days must start at 1 and be sequential. Each day has exactly lunch+dinner for a two-meal plan, or breakfast+lunch+dinner for a three-meal plan. Breakfast uses recipe ID `breakfast_staples`. Other IDs must exist and be allowed by the restrictions.

Invalid request fields, unknown exclusions, out-of-range or out-of-ICT GPS, and invalid schedules return HTTP 422.

## Plan/recalculation response

Both successful routes return:

- `catalog_notice`, `budget_pkr`, `days`, `headcount`, `meals_per_day`, `dietary_conditions`, `disclaimer_en`, `disclaimer_ur`, and `ai_used`.
- `resolved_zone`: `{zone_id,name_en,name_ur,matched_by,lat,lng,location_label}`; match is `manual` or `gps_nearest`.
- `meal_plan`: bilingual summaries and a schedule of day rows with meals containing slot, recipe ID, and bilingual dish names.
- `effective_excluded_skus[]`: SKU ID, bilingual names, and source (`checkbox`, `text`, or `checkbox_and_text`).
- `cart_items[]`: same items as the first retailer in `stores_ranked`.
- `stores_ranked[]`: five purchaseable retailer estimates sorted by total, then delivery time.
- `bachat_advisor`: `{triggered,tip_en,tip_ur,suggested_swap}`; triggers only when the cheapest retailer estimate exceeds budget.
- `gov_rates_meta`: snapshot time, USC/PBS statuses and dates, row counts, bilingual notices.
- `best_value_mix`: nearby estimate or `null` when no eligible nearby place is found.

A retailer row includes rank, store ID, bilingual names, store URL, estimated delivery minutes, delivery/purchaseability flags, availability notice, item subtotal, delivery fee, total, budget delta, and item rows. `total_cost_pkr` equals the item subtotal plus modeled delivery after the free-delivery threshold. `budget_delta_pkr = budget_pkr - total_cost_pkr`; positive means below budget. These are estimates, not live offers.

Shopping items include SKU ID, bilingual names, required quantity/unit, selected quantity, pack label and pack rows, line total, tolerance flag, and price source. Pack rows include label, size, count, price, line total, and source.

## Nearby mix

A non-null mix has `total_mix_cost_pkr`, `savings_vs_best_single_store_pkr`, `is_complete`, `unpriced_items[]`, and `stops[]`. Total and savings are null when incomplete; savings can be negative. Each stop contains channel (`local_karyana` or `supermarket`), name, address, distance, maps URL, subtotal, and shopping items. There can be up to two stops.

The mix has no delivery cost. Local-shop items use available USC/PBS reference packs; supermarket estimates use the matched configured retailer table or Imtiaz fallback. Geoapify supplies the place, but its prices, stock, and opening status are not verified there. Savings compare a no-delivery mix subtotal with an online retailer estimate that may include delivery, so they are not like-for-like checkout savings. The mix is not an order, confirmed cart, or route optimizer.

## Bachat and dietary rules

A suggested swap contains day, lunch/dinner slot, removed and added recipe IDs, and deterministic `estimated_savings_pkr`. Python validates the swap and recalculates its savings; Groq does not calculate money or quantities.

Condition IDs: `high_bp`, `low_bp`, `diabetic_friendly`, `no_eggs`, `no_dairy`, `gluten_free`, `low_uric_acid`, `vegetarian`, `low_spice_gerd`. High BP takes precedence over low BP. Exact recipe and ingredient rules are in `backend/app/dietary.py` and `backend/app/pricing_engine.py`. These rules are not medical advice or a guarantee against allergens/cross-contact.

## Rate sync and environment

`GROQ_API_KEY` enables Groq; `GEOAPIFY_API_KEY` enables geocoding/nearby POIs; `ENABLE_WEEKLY_CRON=true` enables optional weekly USC/PBS reference sync when APScheduler is installed. Manual sync: `python -m app.gov_scraper --sync` from `backend/`. Failed/malformed sources retain last-good rates. USC rows are inactive references; PBS SPI is a survey, not retailer pricing.
