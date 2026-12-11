# TEAM TASKS & 24-HOUR EXECUTION PLAN — RationSmart

## 1. Strict File Ownership (Zero Merge Conflicts)

* **Ahmed (Frontend, UX & Localization Lead):** Exclusively owns `frontend/**`.
* **Abdullah (Backend, Math Engine & Groq AI Lead):** Exclusively owns `backend/**`.
* **Shared Steering Docs:** `docs/**` — only modified by mutual agreement.

---

## 2. Ahmed's Schedule (`frontend/**`)

### Hours 0 – 3: Project Scaffold, Types & Bilingual Dictionary
* Scaffold Vite + React + TypeScript + Tailwind CSS inside `frontend/`.
* Configure `public/manifest.json` and mobile-first viewport settings in `index.html`.
* Create `src/types/api.ts` matching `docs/API_CONTRACT.md` verbatim.
* Create `src/mocks/planResponse.ts` using the sample JSON response in `docs/API_CONTRACT.md` so UI development runs completely independently of the backend.
* Build `src/i18n/translations.ts` with all English (`en`) and Roman Urdu (`ur`) strings.

### Hours 3 – 7: Input Form, Geolocation & Pantry Drawer
* Build `src/components/Header.tsx` with **RationSmart** branding, resolved Islamabad sector badge, and instant `[EN | Roman Urdu]` toggle.
* Build `src/components/PlannerForm.tsx`:
  * Budget input (`Rs.`) with quick-tap preset chips (`Rs. 3,000`, `Rs. 5,000`, `Rs. 8,000`).
  * Days (`1–14`) and Headcount (`1–15`) steppers.
  * Meals/Day segmented toggle (`2 Meals` vs. `3 Meals`).
* Implement `src/hooks/useGeolocation.ts` for browser GPS capture with automatic fallback to the manual Islamabad Sector dropdown (`F_SECTORS`, `G_SECTORS`, `I_SECTORS`, `E_SECTORS`, `BLUE_AREA`, `DHA_BAHRIA`).
* Build `src/components/PantryDrawer.tsx` with staple checkboxes (`Salt`, `Red Chili`, `Turmeric`, `Atta`, `Oil`, `Zeera`) and Roman Urdu free-text input (*"ghar mein kya hai?"*).

### Hours 7 – 12: Store Comparison Cards, Meal Schedule & Bachat Banner
* Build `src/components/StoreCard.tsx`:
  * `#1` Top Store hero card highlighting grand total, items subtotal, delivery fee, remaining budget delta, and grouped retail pack breakdown.
  * Expandable accordion cards for runner-up Islamabad stores (`#2` to `#5`) in ascending price order.
* Build `src/components/MealPlanList.tsx` displaying day-by-day dish slots with bilingual AI rationale.
* Build `src/components/BachatBanner.tsx` for over-budget alerts with a 1-tap **"Apply Swap"** button.
* Build `src/components/LoadingSkeleton.tsx` and `src/utils/formatters.ts` (PKR currency formatting + WhatsApp grocery list copy helper).

### Hours 12 – 17: Live API Wiring & Interactive Recalculation
* Implement `src/services/api.ts` connecting `GET /api/v1/meta`, `POST /api/v1/plan`, and `POST /api/v1/recalculate`.
* Switch `USE_MOCK_API = false` and integrate with Abdullah's live FastAPI endpoints.
* Wire live pantry pill toggling and the 1-tap Bachat swap button to `POST /api/v1/recalculate`.
* Persist language preference and form inputs in `src/hooks/useLocalStorage.ts`.

### Hours 17 – 21: Mobile Polish & Production Deployment
* Audit responsive layout at `375px` mobile width across both `EN` and `Roman Urdu` modes.
* Deploy `frontend/` to Vercel or Netlify with `VITE_API_BASE_URL` pointing to Abdullah's deployed backend.
* Generate a scannable QR code for the pitch deck slide.

### Hours 21 – 24: Joint Demo Rehearsal & Final Audit
* Run all end-to-end UI scenarios from `docs/TESTING.md` with Abdullah on a physical smartphone over mobile data.

---

## 3. Abdullah's Schedule (`backend/**`)

### Hours 0 – 3: FastAPI Setup, Pydantic Schemas & Curated Data
* Scaffold FastAPI application in `backend/app/` (`main.py`, `config.py`, CORS middleware).
* Define strict Pydantic v2 models in `backend/app/schemas.py` matching `docs/API_CONTRACT.md`.
* Author `backend/data/recipes.json` covering all **15 Pakistani household dishes** with exact per-serving ingredient weights (`g`/`ml`) and cost tiers (`economy`, `mid`, `treat`).
* Author `backend/data/skus.json` (~32 canonical grocery items) and `backend/data/islamabad_zones.json`.

### Hours 3 – 7: Islamabad Store Catalogs & Deterministic Pricing Engine
* Author `backend/data/stores_islamabad.json` for all **5 Islamabad stores** (`Imtiaz`, `Metro Online`, `Al-Fatah`, `Krave Mart`, `pandamart`) with realistic PKR pack prices, zone delivery fees, and free-delivery thresholds.
* Implement `backend/app/data_loader.py` and `backend/app/location.py` (lat/lng to Islamabad sector resolver).
* Implement `backend/app/pricing_engine.py`:
  * Ingredient scaling (`qty_per_serving * headcount`) + breakfast staples when `meals_per_day == 3`.
  * Pantry exclusion subtraction.
  * **15% Pack-Sizing Tolerance Rule** (`TOLERANCE = 1.15`).
  * Zone delivery fee calculation and ascending `total_cost_pkr` store ranking.

### Hours 7 – 12: Unit Testing & Groq API Integration
* Write and run `backend/tests/test_pricing_engine.py` verifying `300ml -> 500ml`, `570ml -> 500ml`, `650ml -> 1000ml`, and free-delivery thresholds.
* Implement `backend/app/groq_service.py` using `llama-3.3-70b-versatile` in JSON Object Mode:
  * Call #1: `MealCuratorAndPantryParser` (with recipe ID validation and repair guardrails).
  * Call #2: Conditional `BachatAdvisor` (with deterministic savings verification).
* Implement `backend/app/fallback_service.py` for zero-crash offline/rate-limit resilience.

### Hours 12 – 17: REST Endpoints & Integration Testing
* Expose `GET /api/v1/health`, `GET /api/v1/meta`, `POST /api/v1/plan`, and `POST /api/v1/recalculate` in `backend/app/routers/plan.py`.
* Write `backend/tests/test_api_endpoints.py` and verify `< 1.2s` latency for `/plan` and `< 20ms` for `/recalculate`.
* Support Ahmed during live frontend-to-backend integration and fix any payload edge cases.

### Hours 17 – 21: Price Tuning & Backend Deployment
* Calibrate store item prices across `stores_islamabad.json` so typical budgets (`Rs. 4,000 – 8,000`) produce realistic rankings and trigger the Bachat Advisor cleanly when underfunded.
* Deploy `backend/` to Render or Railway with `GROQ_API_KEY` configured in environment variables.

### Hours 21 – 24: Joint Demo Rehearsal & Final Audit
* Run all test cases in `docs/TESTING.md` and complete `docs/PROJECT_AUDIT_PLAN.md` with Ahmed before submission.