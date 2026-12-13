# RationSmart Backend

FastAPI backend for bilingual Pakistani meal planning, deterministic grocery estimates, and optional nearby-shop price mixes. Runtime catalogs are loaded and validated from `data/` at startup. There is no database.

## Local setup (Windows PowerShell)

From the repository root:

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env and add API keys only for services you want to enable.
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Swagger UI: `http://127.0.0.1:8000/docs`.

The backend reads `backend/.env` and process environment variables. `.env.example` contains blank placeholders. Never put real keys in documentation, source control, or the frontend bundle.

## Environment variables

| Variable | Purpose | Default / behavior |
| --- | --- | --- |
| `GROQ_API_KEY` | Enables optional Groq meal curation and Bachat advice. | Empty means deterministic plan generation. |
| `GROQ_BASE_URL` | Groq-compatible API base URL. | `https://api.groq.com/openai/v1` |
| `GROQ_PRIMARY_MODEL` | First Groq model. | `openai/gpt-oss-120b` |
| `GROQ_RETRY_MODEL` | Retry model after HTTP 429 from the first model. | `openai/gpt-oss-20b` |
| `GROQ_TIMEOUT_SECONDS` | Groq request timeout. | `6.0` |
| `GEOAPIFY_API_KEY` | Enables typed location search and nearby shop/big-mart POI discovery. | Empty means no Geoapify results; manual zones still work for retailer estimates. |
| `ENABLE_WEEKLY_CRON` | Enables scheduled reference-rate sync. | `false`; APScheduler must be installed. |
| `ALLOWED_ORIGINS` | Additional comma-separated CORS origins. | Local Vite origins are allowed by default. |
| `GEMINI_API_KEY` | Reserved environment placeholder only. | The current application does not call Gemini. |

Groq requests use JSON-object mode. Python remains responsible for quantities, pack counts, fee math, ranking, and savings. Missing keys, timeouts, invalid responses, and provider errors use the deterministic fallback where possible.

## Run the frontend against this API

In another PowerShell window:

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

The frontend example config uses `/api/v1`; Vite proxies that path to `http://127.0.0.1:8000`. Ensure `VITE_USE_MOCK_API=false` to use the backend. If this variable is absent, the frontend defaults to demo/mock planning mode. Location suggestions still require the running API and Geoapify key.

## API routes

All routes use the `/api/v1` prefix:

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Process health response. |
| GET | `/meta` | Recipe, pantry, zone, slot, and dietary metadata. |
| GET | `/locations/search?query=...` | Geoapify place suggestions filtered to ICT. |
| POST | `/plan` | Creates a meal plan, five retailer estimates, optional Bachat advice, and optional nearby mix. |
| POST | `/recalculate` | Reprices a submitted schedule and exclusions without meal-curation AI. |

See [API_CONTRACT.md](API_CONTRACT.md) for field constraints and response shapes.

## Pricing and data caveats

The catalog includes 15 lunch/dinner recipes, 33 grocery SKUs, five retailer pack-price tables, and six delivery-zone groups. Retailer prices, delivery times, and fees are estimates, not live offers, stock levels, or checkout totals. The 15% lower-pack tolerance, ingredient quantities, delivery rules, and all arithmetic are deterministic Python calculations.

`usc_local_market` is a non-purchaseable reference catalog. USC rows are inactive references; PBS SPI rows are survey observations. The nearby `local_karyana` label identifies a Geoapify place, but its prices come from available reference rates rather than that shop's actual price list. The supermarket estimate comes from the matched configured retailer table, falling back to Imtiaz if necessary. Nearby results are not verified for opening status, stock, or exact shop suitability.

The multi-shop mix is limited to the closest eligible local shop and supermarket within 3 km. It has no delivery charge or purchase flow. Its savings compare a no-delivery mix subtotal to an online retailer estimate that can include delivery. It is an indicative comparison, not like-for-like checkout savings. Geoapify errors, missing keys, or no eligible places can make the mix unavailable. There is no static POI fallback.

USC and PBS reference snapshots can be manually refreshed from this directory:

```powershell
python -m app.gov_scraper --sync
```

The optional scheduler runs on Saturday at 23:00 in `Asia/Karachi` when `ENABLE_WEEKLY_CRON=true`. Source-specific errors retain the last accepted rates; snapshot replacement is atomic. This does not create live local retail pricing.

Dietary rules are deterministic recipe and ingredient constraints, not clinician advice or a guarantee against allergens/cross-contact. The response includes a medical disclaimer.

## Tests and deployment

Backend tests are under `tests/`. To run them from the repository root:

```powershell
python -m pytest backend/tests
```

The root includes Vercel build and ASGI adapter configuration. These files support deployment setup but do not prove that a deployed instance or its environment variables have been verified.