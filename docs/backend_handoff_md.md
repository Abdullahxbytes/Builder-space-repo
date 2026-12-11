# BACKEND HANDOFF & AGENT STEERING — RationSmart

> **Owner:** Abdullah (Backend, Math Engine & Groq AI Lead)
>
> **Scope Boundary:** You and your coding agent exclusively own `backend/**`. Do **not** modify `frontend/**`. Strictly adhere to `docs/API_CONTRACT.md`, `docs/SCORING.md`, and `docs/AI_SPEC.md`.

## 1. Execution & Startup Strategy

* **Zero-Database In-Memory Architecture:** Load `backend/data/*.json` (`recipes.json`, `skus.json`, `stores_islamabad.json`, `islamabad_zones.json`) once at FastAPI startup (`lifespan` context manager in `app/main.py`). Validate cross-references on boot so any missing `sku_id` or `recipe_id` raises an immediate startup error rather than crashing mid-demo.
* **CORS Configuration:** Enable `CORSMiddleware` allowing `http://localhost:5173` (Vite dev server) plus any origin configured in `ALLOWED_ORIGINS` so Ahmed's deployed Vercel/Netlify frontend connects cleanly.
* **Swagger Verification:** Keep FastAPI's built-in `/docs` endpoint enabled so you and Ahmed can test `POST /api/v1/plan` and `POST /api/v1/recalculate` interactively before wiring the UI.

## 2. Pydantic Contract Rules (`backend/app/schemas.py`)

* Mirror every request/response field name, type, and validation bound in `docs/API_CONTRACT.md` verbatim (`budget_pkr >= 500`, `days: 1..14`, `headcount: 1..15`, `meals_per_day: Literal[2, 3]`).
* Always populate both `name_en` and `name_ur` (plus `summary_en`/`summary_ur` and `tip_en`/`tip_ur`) so Ahmed's client-side language toggle never hits `null` strings.

## 3. Curated Data Integrity (`backend/data/*.json`)

1. **`recipes.json` (15 Pakistani Dishes):**
   * Must contain all 15 `recipe_id`s listed in `docs/SCORING.md` (`daal_channa`, `daal_masoor`, `daal_mash`, `aloo_mutter`, `aloo_palak`, `kadhi_pakora`, `white_chanay`, `anda_chana`, `aloo_anday`, `chicken_pulao`, `aloo_chicken`, `chicken_karahi`, `chicken_qorma`, `chicken_handi`, `chicken_nihari`).
   * Every ingredient quantity must represent **1 standard adult serving** in grams (`g`), milliliters (`ml`), or count (`pcs`), plus standard accompaniment (`120g atta_wheat` for roti dishes or `100g basmati_rice` for rice dishes).
2. **`stores_islamabad.json` (5 Islamabad Online Stores):**
   * Must include `imtiaz`, `metro`, `alfatah`, `kravemart`, and `pandamart`.
   * **Completeness Invariant:** Every single store MUST define at least one retail pack (`pack_size`, `price_pkr`, `label`) for **every** `sku_id` present in `skus.json`. Never allow a store to raise `KeyError` on any dish combination.
   * Each store must define `zone_fees` for all 6 Islamabad `zone_id`s (`F_SECTORS`, `G_SECTORS`, `I_SECTORS`, `E_SECTORS`, `BLUE_AREA`, `DHA_BAHRIA`) and a `free_delivery_threshold_pkr`.

## 4. Core Engines & Guardrails

### A. Deterministic Pricing & 15% Pack-Sizing Engine (`pricing_engine.py`)
* **Zero LLM Math:** All ingredient aggregation, pantry subtraction, pack selection, delivery fee addition, and store sorting must execute in pure Python in `< 5ms`.
* **Breakfast Rule (`meals_per_day == 3`):** Automatically add per-person daily breakfast staples (`1 egg`, `90g atta_wheat`, `4g tea_leaves`, `80ml milk_pack`, `10g sugar`, `10ml cooking_oil`) on top of the scheduled dishes.
* **15% Stretch Tolerance (`TOLERANCE = 1.15`):**
  * Use the exact `select_optimal_packs()` algorithm in `docs/SCORING.md` so `300 ml` $\rightarrow$ `500 ml`, `550 ml` or `570 ml` $\rightarrow$ `500 ml` (`tolerance_applied: true`), and `650 ml` or `700 ml` $\rightarrow$ `1000 ml`.
* **Ascending Store Sort:** Sort `stores_ranked` strictly by `(total_cost_pkr, estimated_delivery_mins)` ascending and assign `rank = 1..5`.

### B. Groq API Integration & Zero-Failure Fallback (`groq_service.py` & `fallback_service.py`)
* **Model & JSON Mode:** Use `llama-3.3-70b-versatile` with `response_format={"type": "json_object"}`, `temperature=0.25`, and a `6.0s` timeout. Retry once on `llama-3.1-8b-instant` if rate-limited (`HTTP 429`).
* **Post-LLM Validation & Repair:**
  * Strip any hallucinated `sku_id`s from `parsed_excluded_sku_ids`.
  * Validate that `schedule` covers every `day` (`1..days`) and every required `slot` with valid `recipe_id`s from `recipes.json`. If any slot is missing or invalid, repair it deterministically from `fallback_service.py`.
* **Conditional Bachat Advisor (Call #2):**
  * Invoke **only** when `stores_ranked[0].total_cost_pkr > budget_pkr`.
  * After Groq suggests a `(day, slot, remove_recipe_id, add_recipe_id)` swap, run `pricing_engine.py` on the swapped schedule (`< 2ms`) to compute the **exact** `estimated_savings_pkr` at the `#1` store.
* **Offline/Timeout Guarantee:** If `GROQ_API_KEY` is unset or Groq fails, seamlessly execute `fallback_service.py` (tier-balanced dish rotation + Roman Urdu keyword pantry matcher) and return `200 OK` with `ai_used: false`.

### C. Fast Recalculation Endpoint (`POST /api/v1/recalculate`)
* Bypass Groq Call #1 completely. Take the provided `schedule` and `excluded_sku_ids`, run `pricing_engine.py` directly (`< 20ms`), and re-evaluate `bachat_advisor` only if the updated `#1` store still exceeds `budget_pkr`.

## 5. Verification Before Integration
* Run `pytest backend/tests/test_pricing_engine.py` before connecting with Ahmed to confirm all 15% pack-sizing boundary cases, free-delivery thresholds, and fallback paths pass cleanly.