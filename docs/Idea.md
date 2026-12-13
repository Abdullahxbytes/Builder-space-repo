# RationSmart Product Idea and Current MVP

**Status reviewed:** 2026-12-13. This document separates the product idea from features present in this checkout.

## The problem

Pakistani households plan meals, check what is already in the kitchen, and compare grocery costs in separate places. Pack sizes, delivery charges, local shopping options, and Roman Urdu descriptions make that comparison harder. A useful plan should connect meals to quantities and estimated checkout costs while making the assumptions visible.

## Product goal

RationSmart is a mobile-first web app for planning everyday Pakistani meals around a household's budget, size, location, pantry, and food preferences. It creates a bilingual English/Roman Urdu schedule and a shopping list, then compares estimated baskets from Islamabad online retailers. When available, it also suggests nearby general stores or marts and splits items across the closest local shop and big mart using reference or catalog prices.

The aim is to help a household decide what to cook and where to shop. RationSmart does not place orders or guarantee a shop's current price or stock.

## Features in the current implementation

- Budget, plan length, household size, and two-meal or three-meal schedules.
- Fifteen Pakistani lunch and dinner recipes, with breakfast staples added for three-meal plans.
- Six broad manual Islamabad zone groups and browser GPS. Geoapify place search uses its Islamabad Capital Territory filter and provider result metadata; suggestions are not separately checked against the bundled boundary polygon.
- Pantry checkboxes and English/Roman Urdu text for items already at home.
- Nine dietary, allergy, or health preference filters, enforced in backend recipe and ingredient logic.
- Optional Groq meal curation and Bachat advice. Deterministic Python logic selects quantities, pack sizes, prices, delivery fees, rankings, and savings. The planner still works with deterministic fallback when Groq is unavailable.
- Estimated baskets for five configured online retailers, sorted by estimated checkout total.
- A nearby-shop plus supermarket split estimate when Geoapify returns suitable places and the required price data is available.
- Store and meal views, grocery list, pantry recalculation, a budget alert and suggested dish swap, English/Roman Urdu labels, and WhatsApp-friendly list copying.

## Important price and location limits

Retailer pack prices, delivery times, and fees are curated estimates, not live retailer checkout data. USC and PBS data are reference sources: USC rows are retained as inactive references, and PBS SPI rows are survey observations rather than shop offers. A nearby shop recommendation identifies a Geoapify place; it does not verify that the shop sells a listed item or uses the displayed estimate. The local-shop channel uses USC/PBS reference rates where mapped; the big-mart channel uses the configured retailer price table.

Nearby discovery searches within 3 km of the selected GPS point or manual zone center. Geoapify discovery requires `GEOAPIFY_API_KEY`; with no key, no matching places, or a provider failure, the split estimate can be unavailable. The manual selector groups sectors rather than listing every address or neighborhood. Typed location search is limited to Geoapify results for Islamabad and is not a complete official address registry; each suggestion is not independently checked against the bundled boundary polygon.

## Not in the current MVP

There is no user login, account database, saved cloud history, payment, retailer cart API, verified local inventory, guaranteed live prices, native mobile app, or full offline service worker. The Vercel configuration is present, but a live deployment is not documented as verified here. Gemini is not connected to the application; the current AI client uses Groq when configured.

See [source of truth](source_of_truth.md) for implementation invariants, [architecture](architecture_md.md) for the runtime flow, and [the API contract](../backend/API_CONTRACT.md) for request and response fields.