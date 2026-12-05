"""Test setup.

Database tests run against TEST_DATABASE_URL (a dedicated Neon test branch), never the dev or main
database. The schema is rebuilt with Alembic once per session (downgrade base → upgrade head, which
also exercises the migrations), and every table is truncated before each DB test.
"""

import os
from pathlib import Path

import pytest
from dotenv import dotenv_values

BACKEND = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND.parent

_dotenv = dotenv_values(REPO_ROOT / ".env")


def _env(name: str) -> str | None:
    return os.environ.get(name) or _dotenv.get(name) or None


TEST_DB_URL = _env("TEST_DATABASE_URL")
TEST_DB_URL_DIRECT = _env("TEST_DATABASE_URL_DIRECT") or TEST_DB_URL

if TEST_DB_URL and TEST_DB_URL in {_env("DATABASE_URL"), _env("DATABASE_URL_DIRECT")}:
    raise pytest.UsageError("TEST_DATABASE_URL must not point at the dev/main database")

# Everything the app reads comes from here, so the app can only ever touch the test database.
os.environ["DATABASE_URL"] = TEST_DB_URL or "postgresql+psycopg://unset@localhost:1/unset"
os.environ.pop("DATABASE_URL_DIRECT", None)
os.environ["APP_PASSWORD"] = "test-password"
os.environ["SESSION_SECRET"] = "test-session-secret-" + "x" * 32
os.environ["ENABLE_SCHEDULER"] = "false"
for key in ("FINNHUB_API_KEY", "INDIAN_STOCK_API_KEY", "NTFY_TOPIC", "NTFY_TOKEN"):
    os.environ[key] = ""

from app.config import get_settings  # noqa: E402

get_settings.cache_clear()

TEST_PASSWORD = "test-password"


@pytest.fixture(scope="session")
def db_engine():
    if not TEST_DB_URL:
        pytest.skip("TEST_DATABASE_URL is not set: database tests skipped")
    from alembic import command
    from alembic.config import Config

    from app.db import init_db

    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.attributes["url"] = TEST_DB_URL_DIRECT
    cfg.attributes["configure_logger"] = False
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    engine = init_db(TEST_DB_URL)
    yield engine
    engine.dispose()


@pytest.fixture
def clean_db(db_engine):
    from sqlalchemy import text

    from app.models import Base

    tables = ", ".join(f'"{t.name}"' for t in Base.metadata.sorted_tables)
    with db_engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    return db_engine


@pytest.fixture
def db(clean_db):
    from app.db import SessionLocal

    session = SessionLocal()
    yield session
    session.rollback()
    session.close()


@pytest.fixture
def app(clean_db, tmp_path):
    from app.main import create_app

    return create_app(frontend_dist=tmp_path / "no-dist")  # API only


@pytest.fixture
def client(app):
    from fastapi.testclient import TestClient

    with TestClient(app) as c:  # runs the lifespan (first-launch seeding)
        yield c


@pytest.fixture
def auth_client(client):
    r = client.post("/api/auth/login", json={"password": TEST_PASSWORD})
    assert r.status_code == 204, r.text
    return client
