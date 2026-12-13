# RationSmart Current Work and Open Items

**Status reviewed:** 2026-12-13. This replaces the original 24-hour, two-owner hackathon schedule. Development now happens in this shared checkout, and frontend, backend, and documentation work can be handled on the same device.

## Implemented in the repository

- [x] React/TypeScript mobile-responsive planner and results views, English/Roman Urdu UI, grocery list and meal schedule.
- [x] Budget, household size, days, meal count, manual Islamabad zone, browser GPS, and Geoapify location suggestions.
- [x] Fifteen recipes, 33 canonical SKUs, five retailer price tables, six delivery zones, breakfast staples, and deterministic pack sizing.
- [x] Pantry checkbox and text exclusions, plus nine deterministic dietary/medical preference rules.
- [x] Optional Groq JSON-mode meal curation and Bachat advice with deterministic fallback and Python-validated math.
- [x] Nearby Geoapify local-shop and supermarket discovery with a cached two-channel split estimate and map links.
- [x] USC/PBS reference-rate parser, checked-in snapshot, and optional weekly scheduler.
- [x] FastAPI routes for health, metadata, location search, plan generation, and recalculation; automated tests are present in `backend/tests/`.
- [x] Vercel configuration files are present. Their presence does not establish that a current production deployment works.

## Remaining product and verification work

1. Add retailer price and stock feeds when reliable access and the MVP business model are clear. Until then, label all prices as estimates.
2. Validate Geoapify results in target neighborhoods and refine the general-store/supermarket classifier against real examples. POIs and their grocery suitability are provider data, not verified shop records.
3. Decide how to collect and show prices from the specific nearby local shop. The current local channel prices items from USC/PBS references where mapped; it does not fetch prices from that shop.
4. Reconcile comparison assumptions: online totals include modeled delivery, while the multi-shop mix subtotal does not.
5. Run the backend test suite and frontend build on the current checkout before calling the MVP release-ready. No test result is asserted by this status document.
6. Complete deployment and production environment verification after the local MVP is accepted.
7. Keep authentication, account sync, payments, retailer cart APIs, and native app work out of MVP until separately prioritized.

## Local run references

See [backend/README.md](../backend/README.md) for Python/API setup and [frontend_handoff_md.md](frontend_handoff_md.md) for frontend mode and API wiring. The API source of truth is [backend/API_CONTRACT.md](../backend/API_CONTRACT.md).