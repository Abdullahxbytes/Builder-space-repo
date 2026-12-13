# RationSmart Architecture and Repository Structure

**Reviewed:** 2026-12-13. This tree reflects the checkout; generated caches, virtual environments, and `frontend/node_modules` are omitted.

## Runtime overview

```mermaid
flowchart TD
  Browser[React + TypeScript web app] -->|GET/POST /api/v1| API[FastAPI]
  Browser -->|GPS permission| GPS[Browser Geolocation]
  API --> Catalogs[Validated JSON catalogs]
  API --> Groq[Optional Groq JSON API]
  API --> Geoapify[Optional location search and nearby POIs]
  Catalogs --> Pricing[Deterministic meal and pack pricing]
  Geoapify --> Mix[Nearby shop + supermarket estimate]
  Pricing --> Response[Plan response]
  Mix --> Response
  Response --> Browser
```

The frontend is a responsive React 19 and TypeScript app built with Vite and Phosphor Icons. It has a PWA manifest, but no service worker or complete offline cache. The backend is FastAPI with Pydantic schemas and in-memory JSON catalogs; it has no database.

## Repository map

```text
api/index.py                         Vercel ASGI adapter for the FastAPI app
backend/
  app/main.py                        FastAPI app, CORS, startup and optional scheduler
  app/config.py                      environment-backed Groq settings
  app/routers/plan.py                health, metadata, location search, plan, recalculate
  app/schemas.py                     strict request and response models
  app/data_loader.py                 JSON loading and catalog validation
  app/location.py                    GPS/zone resolution, ICT boundary, Geoapify queries
  app/dietary.py                     canonical restrictions and recipe allow-list
  app/groq_service.py                Groq JSON-mode curator and optional Bachat advice
  app/fallback_service.py            deterministic schedule repair and pantry parsing
  app/pricing_engine.py              ingredient aggregation, pack selection, delivery math
  app/local_mix.py                   two-channel nearby estimate
  app/gov_scraper.py                 USC/PBS reference snapshot parser and sync
  data/                              recipes, SKUs, stores, zones, boundary, rate snapshot
  tests/                             pytest unit and API tests
frontend/
  src/App.tsx                        app navigation, state, plan and recalculation flow
  src/services/api.ts                typed API client, demo switch, location search
  src/types/api.ts                   frontend request/response types
  src/hooks/useGeolocation.ts        browser GPS, zone fallback, selected place state
  src/components/                    planner, meals, shopping, mix, loading, advisor UI
  src/icons.ts                       Phosphor aliases imported by UI components
  src/mocks/planResponse.ts          demo catalog, plan, and recalculation logic
  src/i18n/translations.ts           English and Roman Urdu UI strings
  src/index.css                      responsive visual system and interactions
  public/manifest.json               browser install metadata
  .env.example                       frontend API base path and mock switch
vercel.json                          optional SPA/API rewrite and build configuration
backend/API_CONTRACT.md              API reference
backend/README.md                    local setup and operating notes
docs/                                product, handoff, architecture, and challenge docs
```

## Request flow

1. The planner collects budget, days, headcount, meal count, location, meal notes, dietary conditions, and pantry exclusions.
2. `/api/v1/plan` checks submitted GPS coordinates against the bundled ICT boundary, resolves a zone, normalizes selected and text-parsed restrictions, and filters the recipe catalog.
3. When a Groq key is configured, Groq proposes a schedule and known pantry SKU IDs using JSON mode. Python repairs and validates the schedule. If Groq is missing or fails, the deterministic selector supplies the schedule.
4. Python combines checkbox exclusions, deterministic English/Roman Urdu pantry parsing, and valid AI-parsed IDs. The pricing engine aggregates ingredients, adds breakfast staples when needed, chooses retail packs, applies delivery fees, and ranks the five configured retailers.
5. The backend queries Geoapify for the nearest eligible local shop and supermarket within 3 km. The mix estimator assigns each SKU using available reference or retailer-catalog pack rates. If the Geoapify key or nearby places are absent, `best_value_mix` may be null.
6. If the cheapest retailer estimate is over budget, the backend may request Bachat copy/swap advice. Python validates the candidate and calculates savings. Recalculation accepts a new schedule or exclusions and reruns deterministic pricing without meal-curation AI.
7. The API returns localized schedule and product names, store estimates, notices, optional Bachat advice, government-rate metadata, and the optional nearby mix.

## HTTP routes

All routes have the `/api/v1` prefix:

- `GET /health`
- `GET /meta`
- `GET /locations/search?query=...`
- `POST /plan`
- `POST /recalculate`

The full field contract is in [backend/API_CONTRACT.md](../backend/API_CONTRACT.md).

## Data and external services

The loader requires 15 recipes, 33 SKUs, five retailer tables, and six zone groups. It validates every recipe ingredient against a SKU, every retailer's pack coverage and zone fees, and auxiliary outlet/rate JSON data. The ICT GeoJSON boundary is loaded lazily by location logic. Government-rate rows are converted into a non-purchaseable benchmark catalog; they are not included in the five purchaseable ranked stores.

`GROQ_API_KEY` enables optional Groq planning and advice. `GEOAPIFY_API_KEY` enables typed location search and nearby POI search. `ENABLE_WEEKLY_CRON=true` enables the optional weekly reference-rate sync. Without Groq, the planner has deterministic fallback. Without Geoapify, there is no live nearby-place fallback; users can still choose a manual zone for retailer comparisons.

Prices and delivery times in retailer tables are estimates, not real-time inventory or checkout quotes. Nearby POI names and locations come from Geoapify and are not independently verified.

## Local development and verification

Setup commands are in [backend/README.md](../backend/README.md). Backend tests live under `backend/tests/`; documentation changes do not imply those tests were executed. Frontend production build can be run from `frontend/` with `npm run build`.