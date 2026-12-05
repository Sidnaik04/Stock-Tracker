# CLAUDE.md — Stock Tracker PWA

Single-user personal app to track Indian (NSE/BSE) and US stocks/ETFs: watchlist, high/low price
alerts with cooldowns, dividends & bonus issues, stock news, holdings/P&L, price charts, and phone
push via ntfy. Full requirements are in `SPEC.md` — read it before starting any phase.

## Stack (decided — do not change without asking)
- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0 (sync, typed `Mapped[]` models), Alembic,
  psycopg 3, Pydantic v2 + pydantic-settings, APScheduler, httpx.
- **Market data libs:** `finnhub` REST via httpx, `yfinance`, `nsepython`, `exchange_calendars`.
- **Database:** PostgreSQL on **Neon**. `DATABASE_URL` uses the pooled connection string
  (`postgresql+psycopg://...?sslmode=require`); `DATABASE_URL_DIRECT` (non-pooled) is used by Alembic.
  Use a separate Neon branch for dev and for tests (`TEST_DATABASE_URL`). Never run tests against main.
- **Frontend:** React + Vite + TypeScript, Tailwind CSS, shadcn/ui, TanStack Query, React Router,
  `lightweight-charts` for price charts, `vite-plugin-pwa`. Mobile-first. Light/dark theme toggle.
- **Tests:** pytest (backend), Vitest for a few critical frontend utils.
- **Hosting:** not decided yet. Keep the app host-agnostic: one process serves the API and the
  built frontend (`frontend/dist`) in production; config only via env vars; add a Dockerfile in the
  final phase.

## Repo layout
```
backend/
  app/
    main.py            # FastAPI app, static frontend mount, lifespan starts scheduler
    config.py          # pydantic-settings
    db.py, models/, schemas/, api/, services/
    providers/         # base.py (interfaces), finnhub.py, indian.py, mock.py, router.py
    worker/            # scheduler.py, jobs.py, market_hours.py, lock.py
    notify/            # ntfy.py
  alembic/
  tests/
frontend/
  src/ (pages/, components/, lib/api.ts, hooks/)
SPEC.md  CLAUDE.md  PROMPTS.md  .env.example  README.md
```

## Non-negotiable rules
1. **All external market data goes through provider interfaces** (`QuoteProvider`,
   `CorporateActionProvider`, `NewsProvider`, `HistoryProvider`, `SearchProvider`). No route or job
   calls yfinance/Finnhub/NSE directly. A `ProviderRouter` picks the provider per market and falls back.
2. **Never crash, never blank.** Any provider exception, timeout (8s), or rate limit → log a warning
   → try the next provider → finally `MockProvider`. Every returned record carries
   `source: "live" | "cached" | "sample"` and `as_of` (UTC) so the UI can show a data-source badge.
3. **Cache in Postgres**, not memory: quotes 3 min, news 30 min, corporate actions 6 h, price history
   1 h intraday / 12 h daily. Read cache first; only fetch on miss/expiry.
4. **Time:** store everything in UTC (`timestamptz`). Market hours via `exchange_calendars`
   (`XNYS` for US, `XBOM` for India — NSE and BSE share the holiday calendar), using the exchange's
   own time zone, so US daylight saving is handled automatically. Display in IST in the UI.
5. **Money:** use `Decimal`/`NUMERIC(18,4)` for prices, quantities, amounts. Never floats in the DB.
6. **Scheduler runs once.** Jobs acquire a lease row in a `worker_lock` table (owner id +
   `expires_at`) before running. Do not use Postgres advisory locks (the Neon pooler runs in
   transaction mode). Multiple web workers must never send duplicate alerts.
7. **Secrets:** only via env vars. Never commit `.env`. Keep `.env.example` up to date. Never log
   API keys, the app password, or the full ntfy topic (mask it: `stk-****9q`).
8. **Auth:** every `/api/*` route requires the session except `/api/auth/login` and `/health`.
9. **Every phase ends with:** migrations applied, `pytest` green, frontend `npm run build` passing,
   a short summary of what changed and how to verify it manually. Then stop and wait.
10. Blocking library calls (yfinance, nsepython) run in a threadpool, never on the event loop.
11. Don't invent data that looks real. Mock data must be clearly flagged `source: "sample"`.
    Don't hard-code market holidays from memory — use `exchange_calendars`.

## Environment variables
| Var | Required | Purpose |
|---|---|---|
| `DATABASE_URL` | yes | Neon pooled URL |
| `DATABASE_URL_DIRECT` | yes | Neon direct URL (migrations) |
| `TEST_DATABASE_URL` | for tests | Neon test branch |
| `APP_PASSWORD` | yes | Single-user login |
| `SESSION_SECRET` | yes | Signs the session cookie (32+ random bytes) |
| `FINNHUB_API_KEY` | optional | Live US quotes, search, company news |
| `INDIAN_STOCK_API_KEY` | optional | Paid Indian data API (adapter stub, used first if set) |
| `NTFY_TOPIC` | optional | Push notifications; long random topic name |
| `NTFY_SERVER` | optional | Default `https://ntfy.sh` |
| `NTFY_TOKEN` | optional | Bearer token for protected topics |
| `APP_BASE_URL` | optional | Used for ntfy click-through links |
| `ENABLE_SCHEDULER` | optional | Default `true`; set `false` in tests |
| `TEST_DATABASE_URL_DIRECT` | optional | Direct URL of the test branch for test migrations; falls back to `TEST_DATABASE_URL` |
| `SAMPLE_ALERTS` | optional | Default `false`. Lets sample (mock) quotes fire alerts, prefixed `[SAMPLE]`. Dev only |
| `LOG_LEVEL` | optional | Default `INFO` |

## Commands
- Backend: `cd backend && uv sync && uv run uvicorn app.main:app --reload`
- Migrations: `cd backend && uv run alembic revision --autogenerate -m "..." && uv run alembic upgrade head`
- Tests: `cd backend && uv run pytest -q` (wipes TEST_DATABASE_URL); `cd frontend && npm test`
- Frontend: `cd frontend && npm run dev` (Vite proxies `/api` → `http://localhost:8000`)
- Prod build: `cd frontend && npm run build` → FastAPI serves `frontend/dist`