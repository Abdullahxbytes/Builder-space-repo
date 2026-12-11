# RationSmart (راشن سمارٹ) — Technical MVP Specification

> **Purpose:** Engineering specification for building the **RationSmart** hackathon MVP. Designed for direct consumption by developers and AI coding agents.
>
> **Core Concept:** A bilingual (**English & Roman Urdu**), mobile-first Progressive Web App (PWA) for Pakistani middle-class households that turns a fixed grocery budget, duration, headcount, and location into a complete Pakistani meal plan, an optimized grocery shopping list, and a ranked comparison of Islamabad online grocery stores (inclusive of zone-based delivery fees).

## 1. Problem Statement & Solution Overview

### Problem

Pakistani middle-class households planning weekly or monthly groceries (*ration*) struggle to translate a fixed cash budget (e.g., PKR 6,000 for 5 days for 4 people) into realistic daily meals. Furthermore, comparing total basket costs across Islamabad online stores is difficult due to varying retail pack sizes, hidden zone-based delivery fees, and accidentally re-buying staples already available at home.

### Solution

**RationSmart** reverses traditional grocery shopping using a **Hybrid AI + Deterministic Math Architecture**:

1. **User Inputs:** Budget (PKR), Number of Days, Headcount, Meals per Day, Location (Islamabad Sector/GPS), optional meal preferences, and items already at home.

2. **AI Layer (LLM API):** Curates a balanced, non-repetitive Pakistani meal plan from a predefined 15-dish pool, parses Roman Urdu/English pantry exclusions, and generates a bilingual "Bachat Tip" if the basket exceeds budget.

3. **Deterministic Math Engine:** Computes exact scaled ingredient quantities, subtracts excluded pantry items, applies a **15% Stretch Tolerance Rule** to select optimal retail pack sizes per store, adds Islamabad zone delivery fees, and ranks stores in ascending order of total checkout cost.

## 2. Target User & Localization

* **Primary User:** Pakistani middle-class families, students, and shared households in Islamabad (3–7 members) managing strict weekly/monthly kitchen budgets on mobile devices.

* **Bilingual UI (English & Roman Urdu):** Instant client-side language toggle using a key-value translation dictionary.

  * *Examples:* `"Enter Budget"` $\leftrightarrow$ `"Apna Budget Likhein"`, `"Number of Days"` $\leftrightarrow$ `"Kitne Din?"`, `"Already at Home"` $\leftrightarrow$ `"Ghar Mein Maujood Cheezein"`, `"Cheapest Store"` $\leftrightarrow$ `"Sab Se Sasta Store"`.

## 3. Tech Stack & Platform

* **Platform:** Mobile-First Progressive Web App (PWA) for instant browser/QR-code access on smartphones.

* **Frontend:** React + Vite + Tailwind CSS.

* **Backend:** Python (FastAPI) or Node.js (Express).

* **Data Layer:** Local structured JSON files (`recipes.json`, `stores_islamabad.json`, `delivery_zones.json`) loaded in memory for zero-latency execution.

* **LLM API:** Google Gemini 2.5 Flash (or Groq `llama-3.3-70b-versatile`) with **Structured JSON Output** enforced via schema.

## 4. Core Functional Requirements (MVP Features)

### 4.1 User Input Screen

1. **Budget (PKR):** Numeric input (e.g., `5000`).

2. **Duration (Days):** Numeric stepper/input (e.g., `1` to `30`).

3. **Headcount (People):** Numeric stepper/input (e.g., `1` to `15`).

4. **Meals Per Day:** Selector (`1`, `2` \[Lunch + Dinner\], or `3` \[Breakfast + Lunch + Dinner\]).

5. **Location:** HTML5 Browser Geolocation (`navigator.geolocation`) mapped to the nearest Islamabad sector, with a manual fallback dropdown (`F-6/F-7/F-8`, `F-10/F-11`, `G-6/G-7/G-8`, `G-9/G-10/G-11`, `I-8/I-9/I-10`, `E-7/E-11`, `DHA / Bahria Town`).

6. **Optional AI Preference Prompt:** Free-text input in English or Roman Urdu (e.g., *"zyada daal, bachon ke liye kam mirch, jumma ko pulao"*).

7. **Already at Home (Pantry Exclusion):**

   * Interactive checklist of staples & spices (*Atta, Cooking Oil, Salt, Red Chili, Turmeric, Zeera, Garam Masala, Onions, Tomatoes, Garlic/Ginger*) so users can uncheck items they already own.

   * Free-text quick parser (e.g., *"ghar mein 5kg atta aur basic masalay hain"*).

### 4.2 Predefined 15-Dish Pakistani Recipe Pool

All recipes define base ingredient quantities for **1 standard adult serving** and are tagged by cost tier:

* **Economy Tier (Daals & Sabzi):** `daal_channa`, `daal_masoor`, `daal_mash`, `aloo_mutter`, `aloo_palak`, `kadhi_pakora`, `white_chanay`.

* **Mid Tier (Eggs & Mixed):** `anda_chana`, `aloo_anday`, `chicken_pulao`, `aloo_chicken_shorba`.

* **Treat / High-Protein Tier:** `chicken_karahi`, `chicken_qorma`, `chicken_handi`, `chicken_nihari`.

* *(If Meals Per Day = 3, Breakfast slots rotate simple staples: `anda_paratha` / `chai_bread` using eggs, flour, oil, sugar, and tea leaves).*

### 4.3 Islamabad Store Catalog & Delivery Engine

* **Included Stores (MVP):**

  1. **Imtiaz Super Market (Islamabad)**

  2. **Metro Online (I-11 Islamabad)**

  3. **Alfatah (Centaurus / F-11)**

  4. **Krave Mart (Islamabad Dark Stores)**

  5. **Pandamart (Islamabad)**

* **Covered MVP Categories:** Flour (*Atta*), Cooking Oil/Ghee, Eggs, Chicken Meat, *Daals* (Channa, Masoor, Mash, Mong), Rice, Basic Vegetables (Onions, Tomatoes, Potatoes, Peas), and Core *Masalas* (Salt, Red Chili, Turmeric, Cumin/Zeera, Coriander Powder, Garam Masala).

* **Delivery Fee Calculation:** Each store defines a zone-based delivery fee table (PKR) and a free-delivery minimum order threshold.

### 4.4 Results & Store Comparison Dashboard

1. **Top Ranked Store Card (Best Value):** Highlights the #1 cheapest store with **Total Checkout Cost (Groceries + Delivery Fee)**, remaining budget balance, and a direct **"Order Online / View Store"** link.

2. **All Stores Ranked List:** Displays all 5 Islamabad stores in **ascending order of total cost**, breaking down `Item Subtotal + Delivery Fee = Grand Total`.

3. **Generated Meal Schedule:** Day-by-day dish rotation with AI-generated English/Roman Urdu rationale.

4. **Smart Shopping List:** Itemized retail packs selected for the chosen store, displaying required quantity vs. chosen pack size (highlighting any 15% stretch savings) and allowing live toggling of pantry exclusions.

## 5. System Architecture & Data Pipeline

### End-to-End Request Flow

```
[User Inputs + Location + Pantry Exclusions]
                    │
                    ▼
┌──────────────────────────────────────────────────────────┐
│ STEP 1: LLM API Call (Structured JSON Mode)              │
│ • Inputs: Budget tier, Total meals, Preferences,         │
│   15-dish catalog IDs, Pantry exclusion text             │
│ • Outputs:                                               │
│   1. Ordered list of dish_ids for each meal slot         │
│   2. Parsed excluded_ingredient_ids                      │
│   3. Meal plan summary (English & Roman Urdu)            │
└───────────────────┬──────────────────────────────────────┘
                    │
                    ▼
┌──────────────────────────────────────────────────────────┐
│ STEP 2: Deterministic Math & Store Pricing Engine        │
│ 1. Multiply per-serving recipe ingredients × Headcount   │
│ 2. Aggregate total required quantity per ingredient_id   │
│ 3. Remove ingredients in excluded_ingredient_ids           │
│ 4. For each of the 5 Islamabad stores:                   │
│    a. Apply 15% Stretch Tolerance Pack-Sizing Rule       │
│    b. Sum retail pack prices = grocery_subtotal          │
│    c. Lookup delivery_fee by store + user_sector         │
│    d. grand_total = grocery_subtotal + delivery_fee      │
│ 5. Sort stores ascending by grand_total                  │
└───────────────────┬──────────────────────────────────────┘
                    │
                    ▼
┌──────────────────────────────────────────────────────────┐
│ STEP 3: Conditional LLM "Bachat Advisor" Call            │
│ • Triggered ONLY IF cheapest_store.grand_total > budget  │
│ • Input: Over-budget amount + selected dishes + items    │
│ • Output: 2-sentence dish/pack swap suggestion in        │
│   English & Roman Urdu to bring total under budget.      │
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
| `GET` | `/api/config` | Returns the 15-dish metadata list, pantry staple checklist items, and Islamabad sector list. |
| `POST` | `/api/optimize` | Accepts `{ budget_pkr, days, headcount, meals_per_day, sector, preferences_text, excluded_ids, already_at_home_text }`. Runs LLM meal selection + deterministic store pack/delivery calculation + conditional Bachat Advisor. Returns ranked stores, meal schedule, and itemized pack breakdown. |
| `POST` | `/api/recalculate` | Fast deterministic-only endpoint triggered when the user manually toggles pantry checkboxes or swaps a dish on the results screen (bypasses LLM for instant `<20ms` UI updates). |