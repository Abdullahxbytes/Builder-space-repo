# RationSmart Source of Truth

**Implementation review date:** 2026-12-13. This describes the code and checked-in datasets in this repository, not future plans or live production behavior.

## Product scope

RationSmart is a bilingual, mobile-first Islamabad grocery and Pakistani meal-planning web app. It accepts a household budget, plan length, headcount, meals per day, location, pantry exclusions, preferences, and supported dietary conditions. It returns a meal schedule, estimated shopping baskets, and an optional nearby-shop split estimate.

There is no user database or account system. Language and planner inputs are stored in browser local storage. The app does not take payment, create retailer carts, or place orders.

## Implemented catalogs

- `backend/data/recipes.json`: 15 lunch/dinner recipes: `daal_channa`, `daal_masoor`, `daal_mash`, `aloo_mutter`, `aloo_palak`, `kadhi_pakora`, `white_chanay`, `anda_chana`, `aloo_anday`, `chicken_pulao`, `aloo_chicken`, `chicken_karahi`, `chicken_qorma`, `chicken_handi`, and `chicken_nihari`.
- `backend/data/skus.json`: 33 canonical grocery SKUs, with English and Roman Urdu names and units (`g`, `ml`, `pcs`).
- `backend/data/stores_islamabad.json`: five configured online retailer price tables, estimated delivery times, six-zone fees, and free-delivery thresholds.
- `backend/data/islamabad_zones.json`: six broad manual selector groups: F, G, I, E, Blue Area, and DHA/Bahria.
- `backend/data/gov_rates_islamabad.json`: last-good USC listing and PBS weekly SPI reference snapshot. This is reference pricing, not a local shop inventory feed.
- `backend/data/islamabad_boundary.geojson`: ICT point-in-polygon boundary used to reject GPS coordinates outside Islamabad and filter nearby POIs.

The loader validates recipe/SKU references, store pack coverage, zone fees, and its JSON catalogs at application startup. The ICT GeoJSON boundary is loaded by location logic when needed. `islamabad_outlets.json` is loaded and structurally checked; live nearby discovery uses Geoapify results, not those anchor records.

## Core rules

1. Groq may choose recipes and suggest pantry exclusions, but Python owns all quantities, pack selection, delivery math, store ranking, and savings arithmetic.
2. Pack sizing uses deterministic selection with an upward tolerance of 15% on the best lower capacity. For example, oil needs of 550 ml or 570 ml can use 500 ml; 650 ml or 700 ml require the next suitable capacity. Multiple packs are considered.
3. Meal ingredients are multiplied by headcount and aggregated across all days. Three-meal plans add breakfast staples per person per day, subject to applicable restrictions.
4. Pantry checkboxes, deterministic text parsing, and valid AI-parsed SKU IDs are combined before retailer pricing. Unknown checkbox SKU IDs are rejected.
5. Five purchaseable retailer quotes are sorted by `(total_cost_pkr, estimated_delivery_mins)`. Each total includes its configured delivery fee unless the basket meets that store's free-delivery threshold.
6. The Bachat Advisor is considered only when the cheapest purchaseable retailer estimate exceeds the budget. Python validates any proposed swap and computes its savings.
7. Recalculation uses the supplied schedule and restrictions without calling the meal-curation request.
8. Medical and allergy filters are deterministic but are not clinical advice or a guarantee against cross-contact. Users must check product labels and consult a clinician where appropriate.

## Dietary conditions

The nine IDs exposed by `/api/v1/meta` are `high_bp`, `low_bp`, `diabetic_friendly`, `no_eggs`, `no_dairy`, `gluten_free`, `low_uric_acid`, `vegetarian`, and `low_spice_gerd`. Python filters excluded recipes and applies documented ingredient changes. If both blood-pressure IDs are present, `high_bp` takes precedence. English and supported Roman Urdu phrases in `preferences_text` can add conditions; the response returns the effective list.

Specific recipe exclusions and quantity adjustments are documented in [the backend handoff](backend_handoff_md.md) and implemented in `backend/app/dietary.py` and `backend/app/pricing_engine.py`.

## Nearby places and split estimate

Geoapify is used for named location search and nearby place discovery. Nearby discovery requests supermarket and convenience/general-shop categories within 3 km, rejects recognized non-grocery places such as juice shops, and keeps the closest qualifying place for each of two channels: `local_karyana` and `supermarket`. Geoapify returns at most 25 results per category request before local filtering. Results are cached per Python process under coordinates rounded to two decimal places; the cache has no time-based expiry.

The mix assigns each required, non-excluded SKU to the lower estimated line total from the available nearby channels; an exact price tie uses the closer place. It returns up to two stops, map links, item estimates, missing-price rows, and a subtotal. Mix totals exclude delivery. A missing Geoapify key or missing suitable places can produce `best_value_mix: null`. A partial mix has null total and savings.

The displayed place is a Geoapify POI, not proof of an open grocery business, current inventory, or its actual price. The local-shop price table uses available USC/PBS reference rates; the supermarket estimate uses the matched configured retailer table or the Imtiaz table fallback. Savings compare the mix subtotal with the cheapest online retailer estimate, which can include delivery; this is not a like-for-like checkout comparison.

Named location search uses Geoapify's ICT place filter and provider state/country metadata. Search suggestions are not separately point-in-polygon checked against the bundled boundary. The six manual zone groups are not an exhaustive official area/address directory.

## Government reference-rate sync

`backend/app/gov_scraper.py` can parse USC product listings and PBS weekly SPI workbook data, normalize pack units, reject implausible changes, and atomically replace the snapshot while preserving last-good rows for failed sources. Run a manual sync with `python -m app.gov_scraper --sync` from `backend/`. `ENABLE_WEEKLY_CRON=true` enables the optional Saturday 23:00 Asia/Karachi scheduler when APScheduler is installed. Syncing is not live pricing from neighborhood shops.

## Current limits

- Store prices, delivery estimates, and zone fees are not live retailer quotes.
- Geoapify access and coverage control address suggestions and nearby discovery. There is no static nearby-shop fallback.
- The multi-shop mix is an estimate, has no delivery charges, and is not a checkout cart or route optimizer.
- The frontend can run mock/demo mode. `frontend/.env.example` sets `VITE_USE_MOCK_API=false`; if unset, the client defaults to demo mode.
- Gemini is not connected; Groq is the optional AI provider.
- Vercel deployment files exist, but a live deployment is not claimed as verified.

## Canonical references

- API schema and examples: [backend/API_CONTRACT.md](../backend/API_CONTRACT.md)
- Backend operations: [backend/README.md](../backend/README.md)
- System flow: [architecture_md.md](architecture_md.md)
- Frontend behavior: [frontend_handoff_md.md](frontend_handoff_md.md)