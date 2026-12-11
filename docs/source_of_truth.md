# SOURCE OF TRUTH — RationSmart (راشن سمارٹ)

## 1. Product Vision & Elevator Pitch
**RationSmart** is a mobile-first, bilingual (**English & Roman Urdu**) budget grocery and meal-planning web application built for middle-class Pakistani households (starting with **Islamabad** for the hackathon MVP).

Given a household's **grocery budget (PKR)**, **number of days**, **headcount**, **meals per day**, **Islamabad location**, and **items already at home**, **RationSmart** curates a culturally authentic Pakistani meal plan from **15 everyday household dishes**, computes exact retail pack quantities using a **15% upward pack-size tolerance rule**, adds zone-based **delivery fees**, and ranks Islamabad online grocery stores in **ascending order of total checkout cost** (cheapest store at `#1`).

---

## 2. Target User Persona
- **Primary User:** Budget-conscious middle-class Pakistani households, salaried families, and shared student/bachelor flats living in **Islamabad** (F, G, I, E sectors, Blue Area, DHA/Bahria).
- **Core Pain Points:**
  1. Grocery budgets get blown because meal planning is disconnected from actual store pack sizes (e.g., buying a 1L oil pouch when 300ml is needed, or overbuying meat/daal).
  2. Comparing carts across multiple online platforms (Imtiaz, Metro, Al-Fatah, Krave Mart, pandamart) plus delivery charges manually is tedious.
  3. Existing Western meal apps do not understand Pakistani staples (*atta, daal, masalas, karahi, pulao*), retail pack increments, or **Roman Urdu**.

---

## 3. Locked MVP Scope (In-Scope vs. Out-of-Scope)

### Strictly IN-SCOPE (24-Hour Hackathon MVP)
1. **User Inputs:**
   - Total grocery budget in PKR (`budget_pkr`, integer, e.g., `5000`).
   - Number of days (`days`, integer `1–14`).
   - Household headcount (`headcount`, integer `1–15`).
   - Meals per day (`meals_per_day`, integer `2` [Lunch + Dinner] or `3` [Breakfast + Lunch + Dinner]).
   - User location (`lat`/`lng` via browser Geolocation API OR manual Islamabad sector selector fallback).
   - Pantry exclusions:
     - Interactive checkbox list of common staples/masalas already at home.
     - Optional free-text input in English or Roman Urdu (e.g., *"ghar mein 5kg atta, namak aur haldi pari hai"*).
   - Optional meal preference note in English or Roman Urdu (e.g., *"zyada daal, bachon ke liye kam mirch, Friday ko pulao"*).
2. **Bilingual UI (`en` & `ur`):**
   - Instant toggle between **English** and **Roman Urdu** across all labels, buttons, dish names, and AI tips.
3. **15 Predefined Pakistani Household Dishes:**
   - Curated pool of 15 authentic Pakistani dishes across Economy, Mid, and Treat tiers (see `SCORING.md`).
4. **Hybrid AI + Deterministic Pricing Engine:**
   - **Groq LLM (`llama-3.3-70b-versatile`)** selects a varied, culturally sensible dish plan and parses Roman Urdu pantry text into SKU exclusions.
   - **Deterministic Python Engine** scales raw ingredients, subtracts pantry exclusions, applies the **15% pack-sizing tolerance rule**, calculates Islamabad zone delivery fees, and ranks all 5 Islamabad online stores cheapest-first.
   - **Conditional AI Bachat Advisor** triggers *only* if the cheapest store exceeds `budget_pkr`, proposing a concrete 1-tap dish swap.
5. **Store Ranking & Actionable Checkout Output:**
   - Single cheapest Islamabad store highlighted at `#1` with full itemized retail pack cart, subtotal, delivery fee, grand total, and direct store link/order checklist, followed by remaining stores in ascending price order.

### Strictly OUT-OF-SCOPE (Do Not Build in Hackathon)
- Live web scraping of store websites or Pakistan Bureau of Statistics (PBS) portals (use curated JSON snapshot in `backend/data/`).
- Local neighborhood *karyana* or Utility Stores offline inventory sync.
- User authentication, login/signup, OAuth, or persistent user accounts.
- In-app payment gateway integration or direct third-party cart API checkout.
- Native Android/iOS builds (build a mobile-first responsive web app / PWA).

---

## 4. Non-Negotiable Engineering Invariants
1. **Zero LLM Math:** The Groq LLM must **never** calculate ingredient grams, retail pack counts, delivery fees, or PKR totals. All arithmetic runs in deterministic Python code.
2. **15% Pack-Size Rule:** Retail packs are selected using the exact `1.15x` upward tolerance rule defined in `SCORING.md` (e.g., `550ml` or `570ml` oil usage maps to a `500ml` pack; `650ml` upgrades to `1000ml`).
3. **Delivery Fee Inclusion:** Every store's `total_cost_pkr` MUST equal `items_subtotal_pkr + delivery_fee_pkr`, respecting each store's zone fee and free-delivery threshold.
4. **Graceful Offline/Rate-Limit Fallback:** If Groq API times out or hits a rate limit during the live demo, the backend must seamlessly fall back to a deterministic rule-based meal selector so the app never crashes.