# PROMPTS.md — paste these into Claude Code one at a time

## Before you start
1. Create a Neon project with three branches: `main` (prod later), `dev`, `test`. Copy the pooled and
   direct connection strings for `dev` and the pooled string for `test`.
2. Create the repo, put `CLAUDE.md`, `SPEC.md` and `PROMPTS.md` in the root, then run `git init` and
   make a first commit.
3. Create `.env` with at least `DATABASE_URL`, `DATABASE_URL_DIRECT`, `TEST_DATABASE_URL`,
   `APP_PASSWORD` and `SESSION_SECRET`. Leave out the API keys at first so you can see the sample data work.
4. Start `claude` in the repo root.

**After each phase:** check the "How to verify" steps yourself, commit, then run `/clear` before the
next prompt. `CLAUDE.md` and `SPEC.md` carry the context between phases.

---

## Phase 0 — Plan (use plan mode: Shift+Tab)
```
Read CLAUDE.md and SPEC.md fully. Produce an implementation plan for the whole app:
the final folder tree, the full SQLAlchemy data model (tables, columns, types, indexes,
unique constraints), provider interfaces and the ProviderRouter fallback order, the scheduler
jobs with their triggers, the API routes, and the frontend routes/components. Point out anything
ambiguous or risky in SPEC.md and propose a decision for each. Do not write code yet.
```
Answer its questions and correct the plan, then approve it.

## Phase 1 — Skeleton, DB, auth, mock data, app shell
```
Implement Phase 1 from the approved plan:
- Backend scaffold per CLAUDE.md: config (pydantic-settings), db session for Neon, Alembic
  (using DATABASE_URL_DIRECT), the full data model as the initial migration, /health.
- Single-password auth (SPEC 2.1) with a session cookie, login rate limit, and an auth guard on /api/*.
- Provider interfaces + MockProvider (SPEC §1) + ProviderRouter that currently only has Mock.
- First-launch seeding of the watchlist (SPEC 2.2).
- Watchlist API (list/add/remove) and a quote endpoint returning source/as_of.
- Frontend scaffold: Vite + React + TS + Tailwind + shadcn/ui + TanStack Query + React Router,
  /api proxy, login page, app shell with bottom tabs and header (bell placeholder, settings icon),
  light/dark/system theme toggle, Watchlist page showing seeded stocks with price, currency,
  change %, market badge and data-source dot.
- pytest setup against TEST_DATABASE_URL with tables created per test session; tests for auth
  guard, seeding, and mock quotes.
- .env.example and a minimal README "Run locally" section.
Finish with migrations applied, tests green, frontend build passing, and a "How to verify" list.
```

## Phase 2 — Real providers, caching, search
```
Implement Phase 2 (SPEC §1 and 2.2):
- FinnhubProvider (quotes, search, company news) with a 50 calls/min limiter; only active when
  FINNHUB_API_KEY is set.
- IndianMarketProvider: yfinance for .NS/.BO quotes, history, dividends, splits/bonus, news and
  search; nsepython for NSE corporate actions and announcements, with failures degrading quietly.
- yfinance as the US fallback when there is no Finnhub key. PaidIndianProvider stub for
  INDIAN_STOCK_API_KEY.
- ProviderRouter full fallback chain, timeouts, provider_health tracking.
- Postgres caching with the TTLs from SPEC; all blocking calls run in a threadpool.
- Search endpoint merging IN + US results; add-by-exact-ticker with quote validation.
- Frontend: search sheet with debounced results and market badges; add/remove; pull-to-refresh;
  60 s auto refresh; tap the data-source dot to see source + as_of.
- Tests: fallback chain with forced failures, cache TTL hit/miss, search merging.
Report which data you verified live vs. only through mocks.
```

## Phase 3 — Alerts, worker, cooldown, simulate
```
Implement Phase 3 (SPEC 2.4 and 2.9 worker status):
- Market-hours module using exchange_calendars (XNYS, XBOM): is_open(market, now), next_open,
  next_close.
- APScheduler started in the FastAPI lifespan (skipped when ENABLE_SCHEDULER=false), with a
  worker_lock lease so only one instance runs jobs. Price-check job every 5 min, only for watchlist
  symbols in currently open markets. Record every run in worker_runs.
- Alert rules API (high, low, enabled), evaluation, cooldown per (stock, type) with the duration
  from Settings (default 3 h), alert_log with sent/suppressed status.
- Simulate Price endpoint using the exact same evaluation path, simulated=true, optional
  ignore-cooldown flag.
- GET /api/worker/status and an enriched /health.
- Frontend: stock detail page (header, market status, alert target editor, Simulate Price with an
  ignore-cooldown checkbox, alert-armed and in-cooldown chips on watchlist rows), and an Alerts tab
  listing the alert history.
- Tests: trigger logic at, above and below targets; cooldown suppression and expiry; simulate path;
  market hours including a US DST boundary and an Indian exchange holiday; worker lock prevents
  double execution.
```

## Phase 4 — Notifications (ntfy + in-app), corporate actions, news
```
Implement Phase 4 (SPEC 2.5, 2.6, 2.8, 2.9 ntfy):
- ntfy sender exactly per SPEC 2.8 (headers, priority, tags, click URL, optional token, timeout,
  one retry, masked topic in logs). Wire it into the alert pipeline; store ntfy_status.
- Settings: cooldown hours, ntfy status + "Send Test Notification" with the inline result,
  provider status panel.
- In-app notification center: bell with unread count, drawer, mark read/all, toast for new alerts
  (30 s polling).
- Corporate actions job (every 6 h): fetch, upsert by (symbol, type, ex_date, amount_or_ratio),
  silent baseline on the first fetch after a stock is added, DIVIDEND/BONUS alerts for genuinely
  new records. Actions tab with Upcoming/Recent sections and dividend/bonus cards (yield,
  ex/record/payment dates).
- News job (every 30 min) + News tab: watchlist-only, merged news + announcements, dedupe,
  per-symbol and announcements-only filters, links open in a new tab.
- Tests: ntfy formatting with respx, ntfy failure handling, new-dividend detection incl. baseline,
  news dedupe and watchlist filtering.
```

## Phase 5 — Holdings, P&L, charts
```
Implement Phase 5 (SPEC 2.3 chart, 2.5 income, 2.7):
- Holding lots CRUD; per-stock and portfolio calculations with Decimal; bonus-adjusted quantity
  and cost computed without mutating lots; USD/INR rate cached 15 min; INR portfolio total plus
  per-currency subtotals; day P&L.
- Expected dividend income and bonus shares on action cards for held stocks.
- History endpoint with range caching. Chart on the stock detail page using lightweight-charts:
  1D line, other ranges as candles, horizontal lines for High/Low targets and average cost, and
  theme-aware colours.
- Portfolio tab: summary cards, holdings list, allocation bar (IN vs US, top holdings), add/edit
  lot sheets.
- Tests: P&L math across multiple lots, bonus adjustment (bonus before vs. after buy date), INR
  conversion, history cache.
```

## Phase 6 — PWA polish, hardening, README checklist
```
Implement Phase 6 (SPEC §5, §6, §7):
- vite-plugin-pwa: manifest, icons (generate simple placeholder icons), app-shell caching,
  last-response caching with an offline banner; installable on Android/iOS.
- FastAPI serves frontend/dist in production with SPA fallback; security headers; Secure cookie
  when behind https.
- Dockerfile (multi-stage: build frontend, then Python runtime) — host-agnostic, no
  platform-specific config yet.
- Review the whole codebase against CLAUDE.md rules and SPEC; list and fix gaps. Make sure every
  test area in SPEC §6 is covered.
- README: Run locally, environment-variable checklist (required vs optional, where to get each),
  and "Verify the background worker" steps exactly per SPEC §7.
Finish with a summary of remaining known limitations.
```

---

## Handy follow-up prompts
- `Something in the UI shows "sample" data even though I set FINNHUB_API_KEY. Check provider_health and the router logs, find out why, and fix it.`
- `Review the last phase's diff for bugs, missing tests, and violations of CLAUDE.md before I commit.`
- `Add a Vitest test for the currency/number formatting utils and the relative-time formatter.`