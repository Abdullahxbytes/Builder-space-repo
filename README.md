# RationSmart (راشن سمارٹ)

> **Bilingual, mobile-first Pakistani meal planner and Islamabad grocery budget optimizer.**  
> Built by **Team Daal Chawal** (**Abdullah & Ahmed**) for **BuilderSpace Challenge 2026**.

**Live Demo:** https://ration-smart-six.vercel.app

---

## Overview

**RationSmart** turns a household's fixed PKR budget, plan duration, headcount, meals per day, location, pantry exclusions, and dietary/health needs into:

1. A varied, culturally authentic **Pakistani meal schedule** (English & Roman Urdu).
2. A **deterministic retail-pack shopping list** using a **15% pack-size stretch tolerance rule**.
3. A **ranked comparison of 5 Islamabad online grocery retailers** (inclusive of zone-based delivery fees & free-delivery thresholds).
4. An optional **Best-Value Split Mix** across the nearest qualifying local shop (*karyana*) and supermarket within 3 km via Geoapify.

**Core Engineering Principle — Zero LLM Math:** Optional Groq AI only curates dishes, parses pantry text, and drafts Bachat advice. All ingredient quantities, pack counts, delivery fees, totals, rankings, dietary filtering, and savings are computed deterministically in Python.

---

## Features

### Household Planning & Localization
- **Flexible Plan Inputs:** Budget (PKR, min `500`, quick presets `3,000` / `5,000` / `8,000`), duration (`1–14` days), headcount (`1–15` people), and meals per day (`2` [Lunch + Dinner] or `3` [Breakfast + Lunch + Dinner]).
- **Bilingual UI (`EN` / `Roman Urdu`):** Instant client-side language toggle across labels, buttons, dish names, store names, dietary filters, and AI/Bachat tips (`frontend/src/i18n/translations.ts`).
- **4-View Responsive Navigation:** `/plan`, `/results`, `/meals`, and `/shopping` with browser `localStorage` persistence for planner defaults and language.
- **PWA Manifest:** Mobile-first responsive interface with `public/manifest.json` (no service worker or full offline cache yet).
- **Antigravity Attribution Widget:** Compact bottom-left floating badge displaying *"Made with Antigravity for BuilderSpace 2026"* on click; auto-fades after 6 seconds (pauses while open) so it never interrupts the user flow.

### Location & Nearby Discovery
- **6 Manual Islamabad Zone Groups:** `F_SECTORS`, `G_SECTORS`, `I_SECTORS`, `E_SECTORS`, `BLUE_AREA`, and `DHA_BAHRIA`.
- **Browser GPS + ICT Boundary Validation:** Uses `navigator.geolocation` and validates coordinates against the bundled `backend/data/islamabad_boundary.geojson` polygon, resolving the nearest Islamabad zone.
- **Typed Location Search (Geoapify):** `GET /api/v1/locations/search?query=...` powered by Geoapify's Islamabad Capital Territory filter.
- **Nearby Store Split Discovery (3 km):** Discovers the closest qualifying `local_karyana` and `supermarket` POIs within 3 km via Geoapify (with category filtering and non-grocery exclusion), cached in-process by rounded coordinates.

### Pakistani Recipe Pool & Dietary Safety
- **15 Everyday Pakistani Dishes** across 3 cost tiers (`backend/data/recipes.json`):
  - **Economy:** `daal_channa`, `daal_masoor`, `daal_mash`, `aloo_mutter`, `aloo_palak`, `kadhi_pakora`, `white_chanay`
  - **Mid:** `anda_chana`, `aloo_anday`, `chicken_pulao`, `aloo_chicken`
  - **Treat:** `chicken_karahi`, `chicken_qorma`, `chicken_handi`, `chicken_nihari`
  - **Breakfast Staples** (`breakfast_staples`) added automatically for 3-meal plans.
- **9 Backend-Enforced Dietary, Allergy & Health Filters** (`backend/app/dietary.py`):
  `high_bp`, `low_bp`, `diabetic_friendly`, `no_eggs`, `no_dairy`, `gluten_free`, `low_uric_acid`, `vegetarian`, and `low_spice_gerd`.
  - Automatically resolves conflicts (`high_bp` takes precedence over `low_bp`).
  - Parses supported English/Roman Urdu phrases from `preferences_text`.
  - Returns bilingual medical/allergy disclaimers in every plan response.

### Smart Pantry, Pricing & Optimization
- **Pantry Exclusion Drawer:** Interactive checkboxes for common staples plus free-text English/Roman Urdu pantry notes (e.g., *"ghar mein 5kg atta, namak aur haldi pari hai"*). Combines checkbox exclusions, deterministic keyword parsing, and valid AI-parsed SKU IDs.
- **33 Canonical Grocery SKUs** (`backend/data/skus.json`) with English/Roman Urdu names and units (`g`, `ml`, `pcs`).
- **15% Pack-Size Stretch Tolerance Rule** (`backend/app/pricing_engine.py`): Prevents overbuying when required usage is within `1.15×` of a smaller pack capacity (e.g., `550 ml` or `570 ml` cooking oil maps to `500 ml`; `650 ml` upgrades to `1000 ml`). Considers multi-pack combinations.
- **5 Ranked Islamabad Online Retailers** (`backend/data/stores_islamabad.json`): Imtiaz Super Market, Metro Online (I-11), Al-Fatah (Centaurus / F-11), Krave Mart, and pandamart — sorted by `(total_cost_pkr, estimated_delivery_mins)` with zone-based delivery fees and free-delivery thresholds.
- **Best-Value Split Mix** (`backend/app/local_mix.py`): Assigns each non-excluded SKU to the lower estimated line total across available nearby `local_karyana` and `supermarket` channels, returning up to 2 stops, map links, missing-price rows, and subtotal.
- **Conditional Bachat Advisor:** Triggered *only* when the cheapest online retailer estimate exceeds `budget_pkr`; proposes a validated 1-tap dish swap with Python-computed savings.
- **Fast Deterministic Recalculation:** Live pantry toggling and dish swaps call `POST /api/v1/recalculate` without invoking meal-curation AI.
- **WhatsApp-Friendly Export:** One-click copy of the formatted store shopping list for WhatsApp sharing.

### AI Fallback & Reference-Rate Pipeline
- **Optional Groq Integration (`backend/app/groq_service.py`):** Uses JSON-mode chat completions (`openai/gpt-oss-120b` primary, `openai/gpt-oss-20b` retry by default). Gracefully falls back to deterministic rule-based meal selection (`backend/app/fallback_service.py`) whenever `GROQ_API_KEY` is missing, rate-limited, or times out.
- **Government Reference-Rate Sync (`backend/app/gov_scraper.py`):** Parses USC product listings (retained as inactive reference data) and PBS weekly SPI workbooks, normalizes units, guards against implausible jumps, and atomically updates `backend/data/gov_rates_islamabad.json`. Manual sync: `python -m app.gov_scraper --sync` from `backend/`. Optional weekly scheduler via `ENABLE_WEEKLY_CRON=true` (Saturday 23:00 `Asia/Karachi`, APScheduler).

---

## Architecture & Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 19, TypeScript, Vite 7, Tailwind CSS 3, Phosphor Icons (`@phosphor-icons/react`) |
| **Backend** | Python 3.12, FastAPI, Pydantic v2, `httpx`, `python-dotenv`, `openpyxl`, `APScheduler` |
| **Data Layer** | Validated in-memory JSON/GeoJSON catalogs in `backend/data/` (no database required) |
| **AI & Places** | Groq API (optional, with deterministic fallback), Geoapify (optional, location search & nearby POIs) |
| **Deployment** | Vercel (`vercel.json`, `api/index.py` ASGI adapter for FastAPI + static `frontend/dist`) |

### Repository Layout

```text
├── api/index.py                     # Vercel ASGI adapter restoring /api/* routes for FastAPI
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI entrypoint, CORS, lifespan loader, optional cron
│   │   ├── config.py                # Environment-backed Groq settings
│   │   ├── routers/plan.py          # /health, /meta, /locations/search, /plan, /recalculate
│   │   ├── schemas.py               # Strict Pydantic v2 request/response models
│   │   ├── data_loader.py           # Startup catalog validation
│   │   ├── location.py              # GPS/zone resolution, ICT GeoJSON boundary, Geoapify client
│   │   ├── dietary.py               # 9 dietary conditions & recipe filtering
│   │   ├── groq_service.py          # Optional Groq JSON-mode curator & Bachat Advisor
│   │   ├── fallback_service.py      # Deterministic scheduler, repair & Roman Urdu parser
│   │   ├── pricing_engine.py        # Scaling, 15% pack rule, delivery fees & store ranking
│   │   ├── local_mix.py             # Two-channel nearby shop + supermarket split estimate
│   │   └── gov_scraper.py           # USC/PBS reference snapshot parser & sync CLI
│   ├── data/                        # recipes.json, skus.json, stores_islamabad.json,
│   │                                # islamabad_zones.json, islamabad_outlets.json,
│   │                                # islamabad_boundary.geojson, gov_rates_islamabad.json
│   ├── tests/                       # Automated pytest unit & integration suite
│   ├── API_CONTRACT.md              # Full REST API contract
│   └── README.md                    # Backend setup & operating notes
├── frontend/
│   ├── src/
│   │   ├── App.tsx                  # Navigation, state, plan & recalculation flow
│   │   ├── components/              # PlannerForm, PantryDrawer, StoreCard, BestValueMixCard,
│   │   │                            # MealPlanList, BachatBanner, Header, LoadingSkeleton,
│   │   │                            # AntigravityBadge
│   │   ├── hooks/                   # useGeolocation, useLocalStorage
│   │   ├── i18n/translations.ts     # English & Roman Urdu dictionary
│   │   ├── mocks/planResponse.ts    # Demo/mock mode data & logic
│   │   ├── services/api.ts          # Typed API client & demo mode toggle
│   │   └── utils/formatters.ts      # PKR & WhatsApp list formatters
│   └── public/                      # manifest.json & favicon.svg
├── docs/                            # Product, architecture, handoff & submission PDFs
├── requirements.txt                 # Root Python runtime dependencies for Vercel
└── vercel.json                      # Vercel build, function & rewrite configuration
```

---

## API Endpoints (`/api/v1`)

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/v1/health` | Service health check (`{"status": "ok"}`) |
| `GET` | `/api/v1/meta` | Returns 15 recipes, pantry staples, 6 Islamabad zones, meal slots, and 9 dietary options |
| `GET` | `/api/v1/locations/search?query=...` | Typed Islamabad place search via Geoapify |
| `POST` | `/api/v1/plan` | Full plan generation: zone resolution, dietary filtering, optional Groq curation (or fallback), pricing, store ranking, optional split mix, and conditional Bachat Advisor |
| `POST` | `/api/v1/recalculate` | Fast deterministic recalculation on pantry toggles or dish swaps (no meal-curation LLM call) |

See [backend/API_CONTRACT.md](backend/API_CONTRACT.md) for full request/response schemas.

---

## Local Development

### 1. Backend (FastAPI)

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

Run tests:

```bash
cd backend
pytest
```

### 2. Frontend (React + Vite)

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Build for production:

```bash
cd frontend
npm run build
```

### Environment Variables

| Variable | Side | Purpose |
| :--- | :--- | :--- |
| `GROQ_API_KEY` | Backend | Optional. Enables Groq meal curation & Bachat advice (deterministic fallback if unset). |
| `GROQ_PRIMARY_MODEL` | Backend | Default: `openai/gpt-oss-120b` |
| `GROQ_RETRY_MODEL` | Backend | Default: `openai/gpt-oss-20b` |
| `GROQ_TIMEOUT_SECONDS` | Backend | Default: `6.0` |
| `GEOAPIFY_API_KEY` | Backend | Optional. Enables typed location search & 3 km nearby store discovery. |
| `ALLOWED_ORIGINS` | Backend | Comma-separated CORS origins (default includes `http://localhost:5173`). |
| `ENABLE_WEEKLY_CRON` | Backend | Optional (`true` enables Saturday 23:00 `Asia/Karachi` reference-rate sync). |
| `VITE_API_BASE_URL` | Frontend | API base URL (e.g. `http://127.0.0.1:8000/api/v1` locally or `/api/v1` on Vercel). |
| `VITE_USE_MOCK_API` | Frontend | Set `false` for live API; defaults to demo/mock mode if unset. |

---

## Important Limits & Disclaimers

- **Estimated Prices Only:** Retailer pack prices, delivery times, and zone fees are curated estimates — not live retailer inventory or checkout quotes.
- **Reference Government Data:** USC listings are retained as inactive references; PBS weekly SPI rows are survey observations, not shop offers.
- **Nearby Split Mix:** Identifies Geoapify POIs within 3 km and excludes delivery charges; partial mixes omit total/savings. Missing `GEOAPIFY_API_KEY` or matching POIs can leave `best_value_mix` null.
- **Medical & Allergy Disclaimer:** Dietary filters are deterministic rule-based helpers, not medical advice or a guarantee against cross-contact. Users should verify product labels and consult a doctor where appropriate.
- **Out of Scope for MVP:** No user login/accounts, saved cloud history, in-app payments, retailer cart checkout API, native mobile app, or offline service worker.

---

## Documentation

- [Product Idea & Current MVP](docs/Idea.md)
- [Source of Truth](docs/source_of_truth.md)
- [Architecture Overview](docs/architecture_md.md)
- [API Contract](backend/API_CONTRACT.md)
- [Submission PDFs](docs/): `docs/prd.pdf` and `docs/architecture.pdf`

---

**Team Daal Chawal** — Abdullah & Ahmed · BuilderSpace Challenge 2026
