# RationSmart (راشن سمارٹ) — Product & Technical Specification

> **Purpose:** Living product and engineering specification for **RationSmart**, aligned with the implemented codebase.
>
> **Core Concept:** A bilingual (**English & Roman Urdu**), mobile-first Progressive Web App (PWA) for Pakistani middle-class households that turns a fixed grocery budget, duration, headcount, dietary needs, and location into a complete Pakistani meal plan, an optimized grocery shopping list, and a ranked comparison of Islamabad online grocery stores (inclusive of zone-based delivery fees).

## 1. Problem Statement & Solution Overview

### Problem

Pakistani middle-class households planning weekly or bi-weekly groceries (*ration*) struggle to translate a fixed cash budget (e.g., PKR 6,000 for 5 days for 4 people) into realistic daily meals. Furthermore, comparing total basket costs across Islamabad online stores is difficult due to varying retail pack sizes, hidden zone-based delivery fees, dietary restrictions, and accidentally re-buying staples already available at home.

### Solution

**RationSmart** reverses traditional grocery shopping using a **Hybrid AI + Deterministic Math Architecture**:

1. **User Inputs:** Budget (PKR), Number of Days (`1–14`), Headcount (`1–15`), Meals per Day (`2` or `3`), Location (Islamabad Zone / GPS), optional dietary & medical conditions, meal preferences, and items already at home.

2. **AI Layer (Groq LLM API + Deterministic Fallback):** Curates a balanced, non-repetitive Pakistani meal plan from a predefined 15-dish pool (filtered by dietary restrictions), parses Roman Urdu/English pantry exclusions and dietary notes, and generates a bilingual "Bachat Tip" with a 1-tap dish swap if the basket exceeds budget. Falls back to a deterministic rule-based planner if the LLM API is unavailable.

3. **Deterministic Math Engine:** Computes exact scaled ingredient quantities, subtracts excluded pantry items, applies a **15% Stretch Tolerance Rule** to select optimal retail pack sizes per store, adds Islamabad zone delivery fees, computes a multi-stop **Best-Value Mix** option, and ranks stores in ascending order of total checkout cost.

## 2. Target User & Localization

* **Primary User:** Pakistani middle-class families, students, and shared households in Islamabad (1–15 members) managing strict weekly/bi-weekly kitchen budgets on mobile devices.

* **Bilingual UI (English & Roman Urdu):** Instant client-side language toggle (`EN` / `Roman Urdu`) using a key-value translation dictionary (`src/i18n/translations.ts`).

  * *Examples:* `"Enter Budget"` $\leftrightarrow$ `"Apna Budget Likhein"`, `"Number of Days"` $\leftrightarrow$ `"Kitne Din?"`, `"Already at Home"` $\leftrightarrow$ `"Ghar Mein Maujood Cheezein"`, `"Cheapest Store"` $\leftrightarrow$ `"Sab Se Sasta Store"`.

## 3. Tech Stack & Platform

* **Platform:** Mobile-First Progressive Web App (PWA) with 4-view navigation (`/plan`, `/results`, `/meals`, `/shopping`).

* **Frontend:** React 19 + TypeScript + Vite + Tailwind CSS + Lucide icons.

* **Backend:** Python (FastAPI + Pydantic v2 + `httpx` + `openpyxl` + `APScheduler`).

* **Data Layer:** Local structured JSON catalogs (`recipes.json`, `skus.json`, `stores_islamabad.json`, `islamabad_zones.json`, `islamabad_outlets.json`, `gov_rates_islamabad.json`) loaded in memory at startup for zero-latency execution.

* **LLM API:** Groq OpenAI-compatible API (`openai/gpt-oss-120b` primary, `openai/gpt-oss-20b` retry by default, configurable via environment variables) with **Structured JSON Output** and automatic deterministic fallback (`fallback_service.py`).

## 4. Core Functional Requirements (Implemented Features)

### 4.1 User Input Screen (`/plan`)

1. **Budget (PKR):** Numeric input (minimum `500` PKR) with quick-select preset chips (`3,000`, `5,000`, `8,000`).

2. **Duration (Days):** Numeric stepper (`1` to `14` days).

3. **Headcount (People):** Numeric stepper (`1` to `15` people).

4. **Meals Per Day:** Selector (`2` \[Lunch + Dinner\] or `3` \[Breakfast + Lunch + Dinner\]).

5. **Location:** HTML5 Browser Geolocation (`navigator.geolocation` mapped to the nearest Islamabad zone) with a manual fallback dropdown covering 6 Islamabad zones (`F_SECTORS`, `G_SECTORS`, `I_SECTORS`, `E_SECTORS`, `BLUE_AREA`, `DHA_BAHRIA`).

6. **Dietary & Medical Conditions:** Selectable checkboxes for 9 conditions (`high_bp`, `low_bp`, `diabetic_friendly`, `no_eggs`, `no_dairy`, `gluten_free`, `low_uric_acid`, `vegetarian`, `low_spice_gerd`) with automatic `high_bp`/`low_bp` conflict resolution, free-text condition detection, and bilingual medical disclaimers.

7. **Optional AI Preference Prompt:** Free-text input in English or Roman Urdu (e.g., *"zyada daal, bachon ke liye kam mirch, jumma ko pulao"*).

8. **Already at Home (Pantry Exclusion):**

   * Interactive collapsible drawer of pantry staples (*Atta, Cooking Oil, Salt, Red Chili, Turmeric, Zeera, Garam Masala, Onions, Tomatoes, Garlic/Ginger*, etc.) so users can check items they already own.

   * Free-text quick parser (e.g., *"ghar mein 5kg atta aur basic masalay hain"*) handled by both the LLM and deterministic Roman Urdu keyword matching.

### 4.2 Predefined 15-Dish Pakistani Recipe Pool

All recipes define base ingredient quantities for **1 standard adult serving** and are tagged by cost tier:

* **Economy Tier (Daals & Sabzi):** `daal_channa`, `daal_masoor`, `daal_mash`, `aloo_mutter`, `aloo_palak`, `kadhi_pakora`, `white_chanay`.

* **Mid Tier (Eggs & Mixed):** `anda_chana`, `aloo_anday`, `chicken_pulao`, `aloo_chicken`.

* **Treat / High-Protein Tier:** `chicken_karahi`, `chicken_qorma`, `chicken_handi`, `chicken_nihari`.

* *(If Meals Per Day = 3, Breakfast slots use `breakfast_staples` — eggs, flour, oil, milk, sugar, and tea leaves).*

### 4.3 Islamabad Store Catalog, Delivery & Reference Rates Engine

* **Included Stores:**

  1. **Imtiaz Super Market (Islamabad)**

  2. **Metro Online (I-11 Islamabad)**

  3. **Alfatah (Centaurus / F-11)**

  4. **Krave Mart (Islamabad Dark Stores)**

  5. **Pandamart (Islamabad)**

* **Covered SKU Catalog (`33` canonical SKUs):** Flour (*Atta*), Cooking Oil/Ghee, Eggs, Chicken Meat, *Daals* (Channa, Masoor, Mash, Moong), White Chana, Basmati Rice, Vegetables (Onions, Tomatoes, Potatoes, Peas, Spinach), Dairy/Breakfast (Yogurt, Milk, Tea Leaves, Sugar, Gram Flour), and Core *Masalas* (Salt, Red Chili, Turmeric, Cumin/Zeera, Coriander, Garam Masala, Ginger/Garlic, etc.).

* **Delivery Fee Calculation:** Each store defines a zone-based delivery fee table (PKR), estimated delivery time (minutes), and free-delivery minimum order threshold.

* **Government Reference Rates Pipeline (`gov_scraper.py`):** Fetches PBS weekly SPI survey reference rates (and retains historical USC listings as reference-only data), with optional weekly `APScheduler` sync (`ENABLE_WEEKLY_CRON`).

### 4.4 Results, Meal Plan & Shopping List Views (`/results`, `/meals`, `/shopping`)

1. **Top Ranked Store Card (Best Value):** Highlights the #1 cheapest store with **Total Checkout Cost (Groceries + Delivery Fee)**, estimated delivery ETA, remaining budget meter, and a direct **"Visit Store"** link.

2. **All Stores Ranked List:** Displays all 5 Islamabad stores in **ascending order of total cost**, breaking down `Item Subtotal + Delivery Fee = Grand Total`.

3. **Best-Value Multi-Store Mix:** Computes an optional multi-stop split across nearby channels (`supermarket`, `local_karyana`, `usc`) and reports potential savings compared to the cheapest single store.

4. **Conditional Bachat Advisor Banner:** Appears when the #1 store exceeds `budget_pkr`, showing a bilingual AI/deterministic tip and a 1-tap **"Apply Swap"** button that updates the schedule via `/api/v1/recalculate`.

5. **Generated Meal Schedule (`/meals`):** Day-by-day Breakfast/Lunch/Dinner rotation with cost-tier badges and bilingual summary rationale.

6. **Smart Shopping List (`/shopping`):** Itemized retail packs for any selected store, displaying required quantity vs. selected pack size (highlighting 15% stretch optimizations), live toggling of pantry exclusions (`/api/v1/recalculate`), and a **Copy WhatsApp List** button.

## 5. System Architecture & Data Pipeline

### End-to-End Request Flow

```
[User Inputs + Location + Dietary Conditions + Pantry Exclusions]
                    │
                    ▼
┌──────────────────────────────────────────────────────────┐
│ STEP 1: Zone & Dietary Filtering (location.py, dietary.py)│
│ • Resolve GPS (lat/lng) or manual zone_id -> Zone        │
│ • Filter 15-dish catalog by selected/parsed conditions   │
└───────────────────┬──────────────────────────────────────┘
                    │
                    ▼
┌──────────────────────────────────────────────────────────┐
│ STEP 2: LLM API Call (Structured JSON Mode + Fallback)   │
│ • Inputs: Budget tier, days, meals/day, preferences,     │
│   filtered dish catalog, pantry exclusion text           │
│ • Outputs:                                               │
│   1. Ordered schedule of recipe_ids per day & slot       │
│   2. Parsed excluded_sku_ids                             │
│   3. Meal plan summary (English & Roman Urdu)            │
│ • Fallback: fallback_service.py if API fails/times out   │
└───────────────────┬──────────────────────────────────────┘
                    │
                    ▼
┌──────────────────────────────────────────────────────────┐
│ STEP 3: Deterministic Math & Store Pricing Engine        │
│ 1. Multiply per-serving recipe ingredients × Headcount   │
│ 2. Aggregate total required quantity per sku_id          │
│ 3. Remove excluded SKUs (checkboxes ∪ text ∪ AI parsed)  │
│ 4. For each of the 5 Islamabad stores:                   │
│    a. Apply 15% Stretch Tolerance Pack-Sizing Rule       │
│    b. Sum retail pack prices = items_subtotal_pkr        │
│    c. Lookup delivery_fee by store + zone_id             │
│    d. total_cost_pkr = items_subtotal_pkr + delivery_fee │
│ 5. Sort stores ascending by total_cost_pkr               │
│ 6. Compute optional multi-stop Best-Value Mix            │
└───────────────────┬──────────────────────────────────────┘
                    │
                    ▼
┌──────────────────────────────────────────────────────────┐
│ STEP 4: Conditional "Bachat Advisor" Call                │
│ • Triggered ONLY IF stores_ranked[0].total_cost > budget │
│ • Output: Bilingual tip + 1-tap dish swap suggestion     │
└──────────────────────────────────────────────────────────┘
```

## 6. Critical Algorithm: Smart Pack-Size Selection (15% Stretch Tolerance)

Stores only sell discrete retail pack sizes (e.g., `500 ml` and `1000 ml` cooking oil; `1 kg` and `5 kg` *atta*). Strictly rounding up wastes budget when a household only slightly exceeds a smaller pack.

### Mathematical Rule

For a given ingredient with total required quantity $Q_{\text{req}}$ and available store pack sizes sorted ascending $[P_1, P_2, \dots, P_n]$:

1. Find the largest single pack or combination of packs $P_{\text{base}}$ such that $P_{\text{base}} < Q_{\text{req}}$, and the next step up $P_{\text{next}} \ge Q_{\text{req}}$.

2. **Tolerance Check:**

   $$\text{If } Q_{\text{req}} \le 1.15 \times P_{\text{base}} \implies \text{Select } P_{\text{base}} \text{ (mark as "15\% stretch optimized")}$$

   $$\text{Else} \implies \text{Select } P_{\text{next}}$$

### Concrete Examples (Cooking Oil: `500 ml` vs `1000 ml`)

* **Required = `300 ml`:** $300 \le 500 \implies$ Select **`500 ml`**.

* **Required = `550 ml` or `570 ml`:** $500 < 570 \le (500 \times 1.15 = 575\text{ ml}) \implies$ Select **`500 ml`** (saves buying a 1L bottle for a 10–14% gap).

* **Required = `650 ml` or `700 ml`:** $650 > 575\text{ ml} \implies$ Select **`1000 ml (1L)`**.

## 7. API Endpoints Specification

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/health` | Health check returning `{"status": "ok"}`. |
| `GET` | `/api/v1/meta` | Returns the 15-dish catalog, pantry staple SKUs, 6 Islamabad zones, meal slots, and 9 dietary condition options. |
| `POST` | `/api/v1/plan` | Accepts `{ budget_pkr, days, headcount, meals_per_day, zone_id, lat, lng, preferences_text, dietary_conditions, excluded_sku_ids, pantry_text, already_at_home_text }`. Runs dietary filtering, LLM meal curation (with fallback), deterministic pack/delivery pricing, best-value mix, and conditional Bachat Advisor. |
| `POST` | `/api/v1/recalculate` | Fast deterministic-only endpoint triggered when the user toggles pantry exclusions or applies a Bachat dish swap on the results screen (bypasses LLM). |
