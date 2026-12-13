# Backend Handoff: Current Contract and Behavior

**Reviewed:** 2026-12-13. The executable contract is defined by `backend/app/schemas.py` and documented in [API_CONTRACT.md](../backend/API_CONTRACT.md). This file describes current code, not a proposed architecture.

## Service

- FastAPI entry point: `backend/app/main.py`; local app import: `app.main:app` from `backend/`.
- JSON catalogs load into memory and are validated during startup by `data_loader.py`.
- No database or user authentication is used.
- CORS defaults to local Vite origins and accepts comma-separated `ALLOWED_ORIGINS`.

## Routes

All routes are prefixed with `/api/v1`:

| Method | Path | Behavior |
| --- | --- | --- |
| GET | `/health` | Returns `{ "status": "ok" }`. |
| GET | `/meta` | Returns dishes, pantry staples, zones, meal slots, and nine dietary options. |
| GET | `/locations/search?query=...` | Geoapify geocoding using its ICT place filter and Islamabad/Pakistan metadata; returns `{ locations: [{ label, lat, lng }] }`. Query length is 3-120 characters. Missing key/provider error yields an empty list. |
| POST | `/plan` | Resolves location, filters recipes, optionally asks Groq to curate meals, prices five retailer catalogs, calculates an optional nearby mix, and evaluates Bachat advice when over budget. |
| POST | `/recalculate` | Validates a supplied schedule and exclusions, reruns deterministic pricing and nearby mix, and returns the same response shape without calling meal-curation AI. |

See [API_CONTRACT.md](../backend/API_CONTRACT.md) for exact request constraints and response types.

## Catalog and pricing behavior

The required catalog contains 15 lunch/dinner recipes, 33 SKUs, five purchaseable retailer price tables, and six broad delivery zones. Three-meal plans add per-person daily breakfast ingredients: one egg, 90 g wheat flour, 4 g tea leaves, 80 ml milk, 10 g sugar, and 10 ml cooking oil, before applicable dietary adjustments.

`pricing_engine.py` aggregates recipe quantities across days and people, applies exclusions and restriction adjustments, selects combinations of store packs using deterministic Python math, calculates zone delivery fees and free-delivery thresholds, and sorts the five purchaseable store estimates by `(total_cost_pkr, estimated_delivery_mins)`. The pack tolerance is 15% on the lower capacity. Groq never calculates quantities, prices, delivery, ranks, or savings.

`usc_local_market` is a reference-only catalog synthesized by the data loader. It is marked non-purchaseable and excluded from `stores_ranked`. Its USC/PBS/fallback estimates are not prices quoted by a named nearby shop.

## Dietary handling

The canonical condition IDs are `high_bp`, `low_bp`, `diabetic_friendly`, `no_eggs`, `no_dairy`, `gluten_free`, `low_uric_acid`, `vegetarian`, and `low_spice_gerd`. They are applied in `dietary.py` and `pricing_engine.py` before and after Groq curation. High BP takes precedence over low BP if both are supplied.

Key deterministic adjustments include: high BP reduces salt by 50% and oil by 25%; low BP adds 100 g yogurt per person/day unless dairy is excluded; diabetic-friendly removes breakfast sugar; no-eggs removes eggs; no-dairy removes milk and yogurt; gluten-free replaces wheat flour with rice at 120:100 by weight; and low-spice halves red chili and garam masala. Recipe filters are also applied. These rules are product constraints, not clinical guarantees.

`/plan` merges explicit conditions with supported English/Roman Urdu phrases in `preferences_text`. Pantry checkboxes and deterministic text parsing are combined with valid model-parsed SKU IDs. Unknown user-supplied exclusion IDs return HTTP 422. `/recalculate` requires `dietary_conditions` and a valid complete sequential schedule so restrictions cannot silently be dropped.

## Groq and fallback

`config.py` loads the backend `.env` and process environment. Set `GROQ_API_KEY` to enable Groq. Defaults are `openai/gpt-oss-120b` and `openai/gpt-oss-20b`, with a six-second timeout and JSON-object response mode. The second model is attempted after HTTP 429 from the first. Missing credentials, request errors, or invalid model JSON use deterministic selection and schedule repair. The over-budget Bachat request is conditional; Python validates any proposed swap and recomputes savings. `ai_used` can be false while the API still returns HTTP 200.

Gemini is not called by the current backend.

## Nearby location search and shop mix

`location.py` uses Geoapify for place discovery and geocoding. Geocoding requests use Geoapify's ICT place filter and retain results whose provider metadata identifies Islamabad, Pakistan; suggestions are not separately point-in-polygon checked. Nearby discovery uses two Geoapify Places category requests (up to 25 features each), straight-line Haversine distance, a 3 km radius, and a process-local cache keyed by `(round(lat, 2), round(lng, 2))`. The cache has no time-based expiry. Manual zones use their configured center for nearby discovery.

The classifier accepts two channels: `local_karyana` (recognized general-store, grocery/cash-and-carry names, or convenience POIs) and `supermarket` (recognized supermarket names or supermarket POIs). Names/categories associated with juice, restaurants, cafes, bakeries, and other non-retail food are filtered. USC outlets are not recommended as shops. The closest eligible POI in returned provider results is retained; the provider cap means the service cannot guarantee it received every nearer shop. POI data is not independently verified.

`local_mix.py` selects packs per required non-excluded SKU and assigns the lower line estimate; exact ties go to the closer place. Local-shop items use available USC/PBS reference packs. Supermarket items use the matched retailer catalog or Imtiaz table fallback. A mix can contain up to two stops, has no delivery-fee calculation, and is not an orderable cart. Its savings compare a no-delivery subtotal with the cheapest online retailer estimate, which may include delivery. Missing prices produce `is_complete: false` and null total/savings. No eligible nearby places or no Geoapify key may result in `best_value_mix: null`.

`islamabad_outlets.json` is loaded and validated but is not the live POI source. There is no static nearby-shop fallback.

## USC/PBS reference sync

`gov_scraper.py` parses the USC product listing and PBS weekly SPI workbook. It normalizes units, applies sanity bounds against accepted rates, and writes a temporary file followed by atomic replacement. A failed source retains its previous rows. Run `python -m app.gov_scraper --sync` from `backend/`. `ENABLE_WEEKLY_CRON=true` enables the Saturday 23:00 Asia/Karachi scheduler if APScheduler is installed. These are references, not live local prices.

## Operations and limits

- Retailer prices, delivery times, and zone fees are estimates; there are no retailer inventory or checkout integrations.
- Geoapify availability and coverage determine address suggestions and nearby shop results.
- Dietary filters are not medical advice and cannot verify product cross-contact.
- Vercel adapter/configuration exists at repository root; deployment is not claimed as verified.
- Backend tests are in `backend/tests/`. Run from the repository root with `python -m pytest backend/tests`; test presence is not a claim they passed in this documentation review.