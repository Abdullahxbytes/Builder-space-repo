# SYSTEM ARCHITECTURE & REPOSITORY STRUCTURE

## 1. Detailed Repository Directory Structure

Both coding agents MUST strictly follow this file layout so frontend and backend modules remain cleanly decoupled and easy to navigate.

```
rationsmart/
├── README.md                              # Quickstart setup, env vars, and live demo instructions
├── .gitignore                             # Ignores node_modules, __pycache__, .env, dist/
│
├── docs/                                  # Agent Steering & Shared Contract Docs (DO NOT DELETE)
│   ├── SOURCE_OF_TRUTH.md                 # Master MVP scope, target user, and engineering invariants
│   ├── ARCHITECTURE.md                    # System pipeline & detailed file structure (this file)
│   ├── DECISIONS.md                       # Locked Architectural Decision Records (ADRs)
│   ├── API_CONTRACT.md                    # Frozen REST endpoints & request/response JSON shapes
│   ├── AI_SPEC.md                         # Groq API prompts, JSON schemas, guardrails, and fallbacks
│   ├── SCORING.md                         # 15-dish ingredient table, 15% pack-size rule & delivery math
│   ├── DESIGN.md                          # Mobile-first UI tokens, layout hierarchy & Roman Urdu strings
│   ├── FRONTEND_HANDOFF.md                # Frontend state, GPS fallback & mock-first build guide
│   ├── TEAM_TASKS.md                      # 2-person file ownership & phased 24-hour execution plan
│   ├── TESTING.md                         # Pack-sizing boundary unit tests & end-to-end demo scenarios
│   └── PROJECT_AUDIT_PLAN.md              # Final pre-submission verification checklist
│
├── backend/                               # Python FastAPI Backend (Owned by Person B)
│   ├── .env.example                       # Template: GROQ_API_KEY, ALLOWED_ORIGINS
│   ├── requirements.txt                   # fastapi, uvicorn, pydantic, httpx, python-dotenv, pytest
│   ├── Dockerfile                         # Optional container config for Render/Railway deployment
│   │
│   ├── data/                              # In-Memory Curated JSON Datasets (Loaded at startup)
│   │   ├── recipes.json                   # 15 Pakistani dishes with per-serving ingredient weights (g/ml)
│   │   ├── skus.json                      # ~32 canonical grocery items, units, categories & pantry flags
│   │   ├── stores_islamabad.json          # 5 Islamabad stores, available retail pack sizes, PKR prices & zone fees
│   │   └── islamabad_zones.json           # Islamabad sector groups (F, G, I, E, Blue Area, DHA/Bahria) & lat/lng bounds
│   │
│   ├── app/
│   │   ├── __init__.py                    # Package initializer
│   │   ├── main.py                        # FastAPI entrypoint, CORS middleware, lifespan data loader
│   │   ├── config.py                      # Environment variables loader (GROQ_API_KEY, model names, timeouts)
│   │   ├── schemas.py                     # Pydantic v2 request/response models strictly matching API_CONTRACT.md
│   │   ├── data_loader.py                 # Loads & validates JSON catalogs into fast in-memory lookup dicts
│   │   ├── location.py                    # Resolves browser (lat, lng) coordinates to nearest Islamabad zone_id
│   │   ├── groq_service.py                # Groq API client: Call #1 (Meal Curator + Pantry Parser) & Call #2 (Bachat Advisor)
│   │   ├── fallback_service.py            # Deterministic rule-based meal selector & Roman Urdu keyword parser (if Groq fails)
│   │   ├── pricing_engine.py              # Scales ingredients, subtracts pantry, applies 15% pack rule, ranks 5 stores
│   │   └── routers/
│   │       ├── __init__.py                # Router package initializer
│   │       └── plan.py            # Endpoints: GET /api/v1/health, GET /api/v1/meta, POST /api/v1/plan, POST /api/v1/recalculate
│   │
│   └── tests/                             # Automated Pytest Suite
│       ├── __init__.py
│       ├── test_pricing_engine.py         # Tests 15% pack tolerance (300ml->500ml, 570ml->500ml, 650ml->1000ml) & delivery fees
│       └── test_api_endpoints.py          # Integration tests for /meta, /plan, and /recalculate payloads
│
└── frontend/                              # React + TypeScript + Vite PWA (Owned by Person A)
    ├── .env.example                       # Template: VITE_API_BASE_URL=http://localhost:8000/api/v1
    ├── index.html                         # Mobile viewport meta tags, PWA manifest link, page title
    ├── package.json                       # react, react-dom, lucide-react, tailwindcss, vite, typescript
    ├── tsconfig.json                      # Strict TypeScript compiler configuration
    ├── vite.config.ts                     # Vite dev server & build config
    ├── tailwind.config.js                 # Custom emerald/amber theme tokens & mobile container utilities
    │
    ├── public/
    │   ├── manifest.json                  # PWA install metadata (name, short_name, theme_color, display: standalone)
    │   └── favicon.svg                    # Clean grocery/budget icon
    │
    └── src/
        ├── main.tsx                       # React DOM root mount
        ├── App.tsx                        # Top-level view state (Input Screen vs. Results Screen) & language provider
        ├── index.css                      # Tailwind directives & base mobile typography rules
        │
        ├── types/
        │   └── api.ts                     # TypeScript interfaces strictly mirroring API_CONTRACT.md
        │
        ├── i18n/
        │   └── translations.ts            # Complete English ("en") & Roman Urdu ("ur") UI string dictionary
        │
        ├── mocks/
        │   └── planResponse.ts            # Realistic sample JSON response from API_CONTRACT.md for Hour-1 UI dev
        │
        ├── hooks/
        │   ├── useGeolocation.ts          # Wraps navigator.geolocation with timeout & Islamabad sector fallback
        │   └── useLocalStorage.ts         # Persists selected language and form defaults across refreshes
        │
        ├── services/
        │   └── api.ts                     # Typed fetch client for GET /meta, POST /plan, and POST /recalculate (with mock toggle)
        │
        ├── utils/
        │   └── formatters.ts              # PKR currency formatter (e.g., "Rs. 5,390") & WhatsApp shopping list text builder
        │
        └── components/
            ├── Header.tsx                 # App branding, Islamabad location pill & instant [EN | Roman Urdu] toggle
            ├── PlannerForm.tsx            # Budget input + preset chips, Days/Headcount steppers, Meals/Day toggle & Sector dropdown
            ├── PantryDrawer.tsx           # Collapsible "Already at Home" staple checkboxes + Roman Urdu free-text input
            ├── BachatBanner.tsx           # Conditional over-budget alert card with bilingual AI tip & 1-tap "Apply Swap" button
            ├── StoreCard.tsx              # #1 Cheapest Store hero card (itemized packs + delivery breakdown) & #2-#5 accordion cards
            ├── MealPlanList.tsx           # Day-by-day Lunch/Dinner/Breakfast schedule with AI rationale summary
            └── LoadingSkeleton.tsx        # Smooth mobile loading state while Groq curates meals

```

## 2. End-to-End System Pipeline

```
+-------------------------------------------------------------------------+
|                    MOBILE-FIRST REACT PWA (Frontend)                    |
|  - Language Toggle (EN / Roman Urdu)                                    |
|  - Inputs: Budget (PKR), Days, Headcount, Meals/Day, Location/Sector    |
|  - Pantry Checklist + Free-Text Roman Urdu ("ghar mein kya hai?")       |
|  - Optional Meal Preference ("kam mirch, Friday ko pulao")              |
+------------------------------------+------------------------------------+
                                     | POST /api/v1/plan
                                     v
+-------------------------------------------------------------------------+
|                       FASTAPI BACKEND (Python)                          |
|                                                                         |
|  [Step 1] Location & Zone Resolver (location.py)                        |
|     - Maps (lat, lng) or manual sector -> Islamabad Delivery Zone       |
|                                                                         |
|  [Step 2] Groq AI Call #1: Meal Curator & Pantry Parser (groq_service)  |
|     - Model: llama-3.3-70b-versatile (JSON Mode, < 500ms)               |
|     - Input: Budget tier, days, meals/day, preferences, pantry_text,    |
|              15-dish catalog + canonical SKU list                       |
|     - Output: Ordered dish_ids[], parsed_excluded_sku_ids[],            |
|               summary_en, summary_ur                                    |
|     - Fallback: fallback_service.py if API times out or rate-limits     |
|                                                                         |
|  [Step 3] Deterministic Grocery & Pack Engine (pricing_engine.py, <5ms) |
|     - Scales per-serving ingredients * headcount across all meals       |
|     - Adds breakfast staples if meals_per_day == 3                      |
|     - Subtracts (checked_excluded_skus U parsed_excluded_skus)          |
|     - For each of 5 Islamabad stores:                                   |
|         * Applies 15% Pack-Sizing Tolerance Rule per SKU                |
|         * Computes items_subtotal_pkr                                   |
|         * Computes zone delivery_fee_pkr (checks free threshold)        |
|         * total_cost_pkr = items_subtotal_pkr + delivery_fee_pkr        |
|     - Sorts stores ascending by total_cost_pkr (#1 = Best Store)        |
|                                                                         |
|  [Step 4] Groq AI Call #2: Bachat Advisor (Conditional, ~300ms)         |
|     - Runs ONLY IF stores[0].total_cost_pkr > budget_pkr         |
|     - Suggests 1 concrete dish swap + bilingual savings explanation     |
+------------------------------------+------------------------------------+
                                     | JSON Response (API_CONTRACT.md)
                                     v
+-------------------------------------------------------------------------+
|                       RESULTS & STORE RANKING UI                        |
|  - #1 Top Store Card (Cheapest Total + Delivery + Itemized Pack List)   |
|  - Over-Budget Alert + 1-Tap "Apply Bachat Swap" Button (if triggered)  |
|  - Day-by-Day Meal Schedule (EN / Roman Urdu)                           |
|  - Runner-Up Islamabad Stores (#2 to #5) in Ascending Cost Order        |
+-------------------------------------------------------------------------+

```

## 3. Latency & Execution Contracts

* **Initial Plan Generation (`POST /api/v1/plan`):** Target `< 1.2s` total (`~450ms` Groq Call #1 + `< 5ms` Python math engine + optional `~350ms` Groq Call #2).

* **Instant UI Recalculation (`POST /api/v1/recalculate`):** Target `< 20ms`. Triggered when the user toggles a pantry exclusion pill on the results screen or clicks **"Apply Swap"** on the Bachat Banner; bypasses Groq Call #1 completely and re-runs `pricing_engine.py` directly.