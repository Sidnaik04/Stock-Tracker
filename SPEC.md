# SPEC.md — Stock Tracker PWA (single user)

A mobile-friendly personal cloud PWA to track Indian stocks (NSE `.NS` / BSE `.BO`) and US
stocks/ETFs: watchlist, high/low alerts with cooldowns, dividends & bonus issues, stock news,
holdings & P&L, price charts, in-app notifications and phone push via ntfy.

---

## 1. Data providers & fallback

### Interfaces (`backend/app/providers/base.py`)
- `QuoteProvider.get_quotes(symbols) -> list[Quote]` — price, prev close, change, change %, currency, as_of, source
- `SearchProvider.search(query) -> list[SymbolMatch]` — symbol, name, exchange, market (`IN`/`US`), currency
- `CorporateActionProvider.get_actions(symbol) -> list[CorporateAction]` — dividends and bonuses
- `NewsProvider.get_news(symbol, since) -> list[NewsItem]`
- `HistoryProvider.get_history(symbol, range) -> list[Candle]` — ranges `1D, 5D, 1M, 6M, 1Y, 5Y`

### Implementations
- **`FinnhubProvider`** (only if `FINNHUB_API_KEY` set): US quotes (`/quote`), symbol search
  (`/search`), company news (`/company-news`, last 7 days). Client-side rate limiter: max 50 calls/min
  (free tier is 60). Price history is **not** from Finnhub (candles are paid); use yfinance.
- **`IndianMarketProvider`**: `yfinance` for `.NS`/`.BO` quotes, history, dividends history, splits/bonus,
  `Ticker.news`, and search (`yf.Search`, filtered to `.NS`/`.BO`). `nsepython` for NSE corporate actions
  (purpose text like "Bonus 1:1", "Dividend - Rs 5 Per Share", with ex-date and record date) and
  corporate announcements. **NSE often blocks cloud IPs.** `nsepython` failures must degrade quietly
  to yfinance-only data, never break the request. If `INDIAN_STOCK_API_KEY` is set, a
  `PaidIndianProvider` stub (clear TODOs for the actual vendor) is tried first.
- **US fallback without a Finnhub key:** yfinance for US quotes, history and news, so US stocks still work live.
- **`MockProvider`**: realistic sample data for ~6 Indian + ~4 US symbols. Prices follow a
  deterministic random walk seeded by symbol + 5-minute time bucket, so they move and alerts can fire
  in dev. Includes sample dividends (upcoming + past), one bonus issue, and 3–5 news items per symbol
  with `example.com` links. Everything is tagged `source: "sample"`.
- **`ProviderRouter`**: order per market. US: Finnhub → yfinance → Mock. IN: Paid (if key) →
  yfinance (+ nsepython for actions/announcements) → Mock. Returns the first success, and records
  provider health (last success, last error, consecutive failures) for the Settings page.

### Caching (Postgres tables)
| Data | TTL |
|---|---|
| Quotes | 3 min |
| News | 30 min |
| Dividends / bonuses | 6 h |
| History | 1 h for 1D/5D, 12 h otherwise |
| USD/INR rate (`USDINR=X` via yfinance) | 15 min |

Background polling only for symbols in the watchlist, and only while that symbol's market is open.
Outside market hours, the UI shows the last cached quote with its `as_of` time. A manual refresh may
fetch once, but still respects the cache.

---

## 2. Features & screens

Bottom tab bar on mobile: **Watchlist · Portfolio · Actions · News · Alerts**, plus a Settings icon in
the header. A notification bell in the header shows the unread count.

### 2.1 Login
Single password form (`APP_PASSWORD`). Signed, httpOnly, SameSite=Lax cookie, `Secure` when served
over https, valid for 30 days. Max 5 failed attempts per 15 minutes per IP. Logout in Settings.

### 2.2 Watchlist & search
- Search box with debounced (300 ms) results across Indian and US markets. Each result shows its
  market badge (`NSE`/`BSE`/`US`). Add or remove symbols.
- A symbol not found by search can be added by typing the exact ticker. It is validated with a quote
  fetch first.
- First launch seeds the watchlist with RELIANCE.NS, TCS.NS, INFY.NS, HDFCBANK.NS, ITC.NS, SBIN.BO,
  AAPL, MSFT, NVDA, VOO.
- Each row shows: name, symbol, market badge, price with currency (`₹`/`$`), day change and %
  (green/red), active High/Low targets as chips, status icons (alert armed / in cooldown / upcoming
  dividend or bonus), and a data-source dot (live / cached / sample) with the `as_of` time on tap.
- Pull-to-refresh. Auto-refresh every 60 s while the app is open (reads the cache; the server
  decides whether to fetch).

### 2.3 Stock detail
- Header: price, change, market status (open/closed, next open time in IST).
- **Price chart** (`lightweight-charts`): range tabs 1D / 5D / 1M / 6M / 1Y / 5Y. Line chart for 1D,
  candles otherwise. Horizontal lines mark the High and Low targets and the average buy price if held.
- Alert targets editor (High, Low, enabled toggle) and a **Simulate Price** input + button.
- This stock's holdings lots, corporate actions and news.

### 2.4 High/low alerts & cooldown
- Per stock: optional `high_target`, optional `low_target`, `enabled`.
- Trigger: `price >= high_target` → HIGH alert; `price <= low_target` → LOW alert.
- **Cooldown** per (stock, alert type). Default 3 h, configurable in Settings. While in cooldown, a
  matching trigger is recorded as `suppressed` in the alert log but not notified.
- **Worker:** an APScheduler job runs every **5 min**. For each market that is open now, it fetches
  quotes for watchlist symbols in that market, evaluates rules, writes the alert log, then notifies
  (in-app + ntfy). Uses the `worker_lock` lease so it runs only once at a time.
- **Simulate Price:** runs the exact same evaluation and notification path with a supplied price.
  The log entry is marked `simulated=true` and the ntfy title is prefixed `[TEST]`. It respects
  cooldown by default, with an "ignore cooldown" checkbox.
- **Alert log table:** id, stock, type (`HIGH`/`LOW`/`DIVIDEND`/`BONUS`/`SYSTEM`), price, target,
  message, status (`sent`/`suppressed`/`failed`), simulated, ntfy_status, created_at, read_at.

### 2.5 Corporate actions (dividends & bonuses)
- **Actions tab**, sectioned into *Upcoming* (ex-date ≥ today) and *Recent* (last 90 days).
- Dividend card: amount per share, currency, yield % (amount ÷ current price; annualised when the data
  allows, otherwise labelled "this payout"), ex-date, record date, payment date if known.
- Bonus card: ratio (e.g. `1:1`), ex-date, record date.
- If the user holds the stock: expected dividend income = eligible qty × amount, and bonus shares to
  be received.
- A job every 6 h refreshes actions for watchlist symbols. A record is identified by
  `(symbol, type, ex_date, amount_or_ratio)`. **A new record triggers a DIVIDEND/BONUS alert, except
  on the first fetch after a stock is added.** That first fetch is a silent baseline, so adding a
  stock never floods you with old announcements.

### 2.6 News
- **News tab:** merged feed of news and exchange announcements for watchlist symbols only, newest
  first. Filter chips per symbol and for "Announcements only".
- Each item shows headline, source, time (relative, IST), symbol badge, and opens the article in a
  new tab. Deduplicated by URL and normalised headline.
- Refreshed by a job every 30 min, and on demand (respecting the cache).

### 2.7 Portfolio (holdings & P&L)
- **Lots:** each stock can have multiple buy lots (qty, buy price, buy date, optional fees, note), with
  add / edit / delete.
- Per stock: total qty, average cost, invested, current value, unrealised P&L (₹/$ and %), day P&L.
- **Bonus-adjusted quantity:** bonus issues with an ex-date after a lot's buy date increase the
  effective qty and lower the effective cost per share. Compute this; never mutate the stored lots.
  Show "includes bonus" when it applies.
- **Portfolio totals in INR:** US positions are converted at the cached USD/INR rate (shown with its
  as-of time). Also show per-currency subtotals.
- Simple allocation bar (IN vs US, top holdings).
- No sells or realised P&L in v1 (keep the model extensible: a lot table, not a single row per stock).

### 2.8 Notifications
- **In-app:** bell with unread count, a notification center drawer (list from the alert log, mark
  read / mark all read), and a toast banner when a new alert arrives while the app is open (polled
  every 30 s).
- **ntfy:** `POST {NTFY_SERVER}/{NTFY_TOPIC}` with headers `Title`, `Priority` (high for HIGH/LOW,
  default for DIVIDEND/BONUS), `Tags` (`chart_with_upwards_trend` / `chart_with_downwards_trend` /
  `moneybag` / `gift`), `Click` (deep link to the stock using `APP_BASE_URL` if set), and the optional
  `Authorization: Bearer {NTFY_TOKEN}`. 5 s timeout, one retry. Failures are logged, the alert stays
  in-app, and `ntfy_status=failed`.
- Example body: `RELIANCE.NS hit HIGH ₹2,950.00 (target ₹2,900.00) · +1.8% today`.

### 2.9 Settings
- Cooldown hours (default 3).
- ntfy: configured yes/no, masked topic, **Send Test Notification** button with the result shown inline.
- **Worker status:** scheduler running, last run, next run, open markets now, symbols checked last
  run, recent errors.
- Provider status: which providers are active (keys present), last success/error per provider, and
  whether sample data is in use.
- Theme: light / dark / system.
- Logout.

---

## 3. API (indicative)
```
POST /api/auth/login   POST /api/auth/logout   GET /api/auth/me
GET  /api/search?q=
GET  /api/watchlist            POST /api/watchlist     DELETE /api/watchlist/{id}
GET  /api/stocks/{symbol}      GET  /api/stocks/{symbol}/history?range=
PUT  /api/stocks/{symbol}/alerts           POST /api/stocks/{symbol}/simulate
GET  /api/alerts/log?unread=   POST /api/alerts/log/read   POST /api/alerts/log/read-all
GET  /api/actions?scope=upcoming|recent
GET  /api/news?symbol=&announcements=
GET  /api/holdings   POST /api/holdings/lots   PUT/DELETE /api/holdings/lots/{id}
GET  /api/portfolio/summary
GET  /api/settings   PUT /api/settings   POST /api/settings/test-notification
GET  /api/worker/status        GET /api/providers/status
GET  /health   (no auth: db ok, scheduler running, last worker run)
```

## 4. Data model (indicative)
`stocks` (symbol, name, exchange, market, currency) · `watchlist` (stock_id, position, added_at,
actions_baselined) · `alert_rules` · `alert_cooldowns` (stock_id, type, last_sent_at) · `alert_log` ·
`quote_cache` · `history_cache` · `corporate_actions` · `news_items` · `holding_lots` · `fx_rates` ·
`settings` (key/value) · `worker_runs` (job, started_at, finished_at, ok, details) · `worker_lock` ·
`provider_health`.

## 5. PWA
Manifest (name, icons 192/512 + maskable, theme colours for light and dark), standalone display,
service worker caching the app shell and the last successful API responses for an offline read-only
view with an "offline" banner. Installable on Android and iOS (Add to Home Screen).

## 6. Testing (pytest)
Must cover:
- Provider fallback chain (forced exceptions → mock).
- Cache TTL behaviour.
- Market-hours logic, including a US daylight-saving boundary and an Indian holiday.
- High/low triggers and cooldown suppression.
- Simulate path.
- New-dividend detection, including the silent baseline.
- Bonus-adjusted holdings math.
- INR conversion.
- ntfy request formatting (mocked with `respx`).
- The worker lock preventing double runs.
- Auth guard on routes.

## 7. Delivery checklist (README)
1. The env vars to set, with which are required or optional and where to get each (Finnhub
   dashboard, ntfy app + topic, Neon connection strings).
2. How to verify the background worker: `/health`, Settings → Worker status (last run updates every
   5 min during market hours), the `worker_runs` table, and a Simulate Price that arrives on the phone.