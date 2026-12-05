# Stock Tracker PWA

Single-user app to track Indian (NSE/BSE) and US stocks: watchlist, price alerts, dividends and
bonus issues, news, holdings and P&L, with push notifications via ntfy. See `SPEC.md` for the full
requirements and `CLAUDE.md` for the engineering rules.

## Run locally

Requirements: Python 3.12, [uv](https://docs.astral.sh/uv/), Node 20+, and a Neon project with a
`dev` and a `test` branch.

1. **Configure.** Copy `.env.example` to `.env` and fill in at least `DATABASE_URL`,
   `DATABASE_URL_DIRECT`, `TEST_DATABASE_URL`, `APP_PASSWORD` and `SESSION_SECRET`.
   Generate a session secret with:
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```
   Leave the API keys empty at first: the app then shows clearly-labelled sample data.

2. **Backend.**
   ```bash
   cd backend
   uv sync                     # creates .venv with Python 3.12 and installs dependencies
   uv run alembic upgrade head # creates the tables on the dev branch (uses DATABASE_URL_DIRECT)
   uv run uvicorn app.main:app --reload
   ```
   The API runs on http://localhost:8000. `GET /health` needs no login.

3. **Frontend** (in a second terminal).
   ```bash
   cd frontend
   npm install
   npm run dev                 # http://localhost:5173, proxies /api to :8000
   ```
   Log in with `APP_PASSWORD`. On first launch the watchlist is seeded with 10 symbols.

4. **Tests.**
   ```bash
   cd backend && uv run pytest -q    # runs against TEST_DATABASE_URL; wipes that database
   cd frontend && npm test           # Vitest: formatting utils
   ```

5. **Production-style run.** `cd frontend && npm run build`, then start uvicorn: FastAPI serves
   `frontend/dist` and the API from one process.

API docs are at `/api/docs` once logged in.
