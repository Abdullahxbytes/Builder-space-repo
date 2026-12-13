# Frontend Handoff: Current UI and Integration

**Reviewed:** 2026-12-13. Frontend request and response types are in `frontend/src/types/api.ts`; the authoritative server schema and contract are in [backend/API_CONTRACT.md](../backend/API_CONTRACT.md).

## Current application

The frontend is a responsive React 19, TypeScript, and Vite web app. Main views are planner, results, meals, and shopping. The planner is organized into household, location, and needs steps. Users can select English or Roman Urdu; language and planner values are saved in local storage. A PWA manifest is present, but there is no service worker or complete offline cache.

Implemented controls include:

- Budget, days, household size, and two/three meals per day.
- Browser GPS, six manual zone groups, and typed location suggestions from the backend Geoapify geocoder.
- Nine dietary options and a free-text meal preference.
- A collapsible pantry checklist and English/Roman Urdu pantry note.
- Estimated retailer rankings, meal schedule, selected-store shopping list, pack detail disclosure, pantry recalculation, and conditional Bachat swap.
- Copyable grocery list for WhatsApp, map links for nearby mix stops, and notices for estimated prices.

The UI uses Phosphor React icons via `src/icons.ts` at regular weight. Its grocery-themed loading state announces progress, and CSS turns off transitions and animations for `prefers-reduced-motion`. The app includes a skip link, semantic headings and sections, labels and fieldsets, keyboard-operable controls, and announced recalculation/copy statuses.

## API configuration and modes

`frontend/.env.example` sets `VITE_API_BASE_URL=/api/v1` and `VITE_USE_MOCK_API=false`. Vite proxies `/api` to `http://127.0.0.1:8000` during local development.

The API client treats every value except the literal string `false` as demo mode. If `VITE_USE_MOCK_API` is omitted, mocked planning and metadata are used. Location suggestions still call `/api/v1/locations/search`, so that control needs the backend and `GEOAPIFY_API_KEY` even when planning itself is mocked. `BestValueMixCard` is displayed only in live API mode.

The live API calls are `GET /meta`, `GET /locations/search`, `POST /plan`, and `POST /recalculate`. API request timeouts and error states are handled in `services/api.ts`. See the backend contract for field constraints and response details.

## Results behavior

- The highlighted store is the first row in `stores_ranked`; the backend currently returns the five purchaseable retailer estimates only. The government-rate reference benchmark is not in this ranking.
- Store comparison is collapsed by default. The shopping view allows changing the selected retailer, viewing pack details, marking an item as already at home, and copying the list.
- Pantry changes and Bachat swaps send the current schedule, exclusions, and unchanged `dietary_conditions` to `/recalculate`.
- The nearby mix card is hidden in demo mode. In live mode it displays Geoapify place names, addresses, approximate distance, map links, price estimates, item counts, partial-price notices, and savings when the mix is complete.
- The mix is not a real shop quote or delivery-aware checkout. Local-shop estimates use USC/PBS references where mapped; big-mart estimates use configured retailer pack tables. The estimate notice should remain visible wherever these prices are presented.
- English and Roman Urdu UI translations are in `src/i18n/translations.ts`. API keys remain in snake_case and backend data includes bilingual names and summaries.

## Location behavior

Browser geolocation requests a low-accuracy fix with a five-second timeout and 60-second maximum age. If it fails, the existing/manual zone is retained. A manual zone is one of six broad groups; it is not a full address directory. Typed search sends queries of at least three characters to Geoapify through the backend, using the provider's ICT place filter and Islamabad/Pakistan result metadata. Suggestions are not separately checked against the bundled polygon. Selected coordinates are resolved to the nearest configured zone for retailer delivery fees. Backend plan requests with GPS outside the bundled ICT boundary return HTTP 422.

Nearby place discovery uses a 3 km radius around the selected GPS point or manual-zone center. Geoapify returns at most 25 results for each category request, so the app cannot promise the provider returns every nearer shop. The classifier rejects common non-grocery names/categories but cannot independently confirm a POI is open, sells groceries, or uses the estimated price.

## Integration limits

- Price tables and delivery values are illustrative; there is no live retailer inventory, price, or cart API.
- The local-shop/supermarket mix omits delivery charges and can be unavailable when location data is missing.
- Pantry free-text parsing recognizes known SKU terms; it is not general inventory understanding.
- Dietary rules are backend allow-list and quantity rules, not a guarantee of medical suitability or allergen safety.
- No account sync, payment, order placement, or complete offline mode is implemented.
- Vercel files are configuration only; this handoff does not claim a verified deployment.