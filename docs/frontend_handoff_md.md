# FRONTEND HANDOFF & AGENT STEERING — RationSmart

> **Owner:** Ahmed (Frontend, UX & Localization Lead)
> **Scope Boundary:** You and your coding agent exclusively own `frontend/**`. Do **not** modify `backend/**`. Strictly adhere to `docs/API_CONTRACT.md` and `docs/DESIGN.md`.

---

## 1. Parallel Development & Mock-First Strategy

* **Do NOT wait for Abdullah's backend to start building UI.**
* From Hour 1, create `frontend/src/mocks/planResponse.ts` using the exact JSON payload from `docs/API_CONTRACT.md` and gate API calls behind a single flag in `frontend/src/services/api.ts`:
  ```ts
  const USE_MOCK_API = import.meta.env.VITE_USE_MOCK_API === "true";
  ```
* Build and verify the entire flow—Language Toggle (`EN` / `Roman Urdu`), Input Form, Geolocation fallback, Pantry exclusions, `#1` Store Hero Card, Runner-Up accordions, and Bachat Swap banner—against the mock payload first.
* Once Abdullah's FastAPI server is running on `http://localhost:8000`, set `VITE_USE_MOCK_API=false` in `frontend/.env` to switch seamlessly to live endpoints.

---

## 2. TypeScript Contract Rules (`frontend/src/types/api.ts`)

* Mirror every field name, optional/nullable type, and enum in `docs/API_CONTRACT.md` verbatim (`budget_pkr`, `meals_per_day: 2 | 3`, `budget_delta_pkr`, `tolerance_applied`, `bachat_advisor.suggested_swap`, etc.).
* Never rename snake_case API keys in the transport layer; consume them directly or map cleanly inside `services/api.ts` so integration with Abdullah's Pydantic schemas is zero-friction.

---

## 3. Geolocation + Islamabad Sector Fallback (`useGeolocation.ts`)

1. **Initial Default:** Pre-select `zone_id = "G_SECTORS"` so a user can submit immediately without blocking on browser permissions.
2. **GPS Capture ("Use My Location" Button):**
   * Call `navigator.geolocation.getCurrentPosition(onSuccess, onError, { enableHighAccuracy: false, timeout: 5000, maximumAge: 60000 })`.
   * **On Success:** Store `{ lat: pos.coords.latitude, lng: pos.coords.longitude, zone_id: null }` in form state and display a green badge: `"GPS Active — Detecting Islamabad Sector"`. The backend will return the canonical `resolved_zone` in its response.
   * **On Error / Denied / Timeout:** Show a non-intrusive inline message (*"Location access unavailable — please pick your Islamabad sector"*) and highlight the manual `zone_id` dropdown (`F_SECTORS`, `G_SECTORS`, `I_SECTORS`, `E_SECTORS`, `BLUE_AREA`, `DHA_BAHRIA`).
3. **Manual Override:** If the user manually changes the Islamabad sector dropdown after using GPS, set `lat: null, lng: null` and send the explicitly selected `zone_id`.

---

## 4. Interactive Results Screen Flows

### A. Live Pantry Re-Toggle (`POST /api/v1/recalculate`)
* At the top of the `#1` Store grocery list, render `effective_excluded_skus` as removable pills:
  * Example: `Excluded (At Home): Namak ✕ | Haldi ✕ | Aata ✕`
* Also allow users to tap an **"Exclude / Already Have"** toggle on any item inside the grocery list.
* Whenever `excluded_sku_ids` changes on the results screen:
  1. Immediately call `POST /api/v1/recalculate` passing the current `budget_pkr`, `headcount`, `meals_per_day`, `resolved_zone.zone_id`, updated `excluded_sku_ids`, and current `meal_plan.schedule` (stripped to `{ day, meals: [{ slot, recipe_id }] }`).
  2. Replace the displayed `stores_ranked` and `bachat_advisor` with the `< 20ms` response—no full-page reload or LLM spinner needed.

### B. 1-Tap Bachat Swap (`BachatBanner.tsx`)
* Render `BachatBanner` **only** when `bachat_advisor.triggered === true`.
* Display `tip_en` or `tip_ur` based on the active language toggle.
* If `bachat_advisor.suggested_swap !== null`, render an **"Apply Swap & Save Rs. {estimated_savings_pkr}"** button:
  1. Clone `meal_plan.schedule`.
  2. Find the matching `(day, slot)` and replace `recipe_id` (`remove_recipe_id` $\rightarrow$ `add_recipe_id`).
  3. Call `POST /api/v1/recalculate` with the updated schedule so the `#1` store total drops live on screen.

### C. WhatsApp / Clipboard Grocery List Export (`utils/formatters.ts`)
* Clicking **"Copy List for WhatsApp"** on any store card formats a clean bilingual/PKR text summary and writes it via `navigator.clipboard.writeText(...)` with a `"Copied to clipboard!"` toast:
  ```text
  🛒 RationSmart — Imtiaz Super Market (Islamabad)
  📍 Zone: G-Sectors | 5 Days, 4 People
  • Cooking Oil — 500 ml Pouch x1 (Rs. 285)
  • Daal Channa — 1 kg Pack x1 (Rs. 310)
  ...
  🚚 Delivery Fee: Rs. 150
  💰 Total: Rs. 5,390 (Rs. 610 under budget!)
  ```

---

## 5. Bilingual & State Persistence Rules

* **Client-Side Language State (`"en" | "ur"`):** Store in `localStorage` (`rationsmart_lang`). Every backend object returns both `name_en` and `name_ur` (plus `summary_en` / `summary_ur` and `tip_en` / `tip_ur`), so toggling `[EN | Roman Urdu]` updates every label and card instantaneously.
* **Form Persistence:** Save last-used `budget_pkr`, `days`, `headcount`, `meals_per_day`, and `zone_id` in `localStorage` (`rationsmart_form`) so accidental browser refreshes during the hackathon demo preserve user inputs.
* **Mobile Viewport Guardrails:** Ensure no horizontal scroll (`overflow-x-hidden`), minimum `44px` tap targets on steppers/pills, and `inputMode="numeric"` on the PKR budget field so smartphones open the numeric keypad.