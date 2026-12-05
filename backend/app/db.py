"""Database engine and sessions.

Neon's pooled endpoint runs PgBouncer in transaction mode, so psycopg 3 server-side prepared
statements must be disabled (prepare_threshold=None).
"""

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.config import get_settings, normalize_db_url

_engine: Engine | None = None
_sessionmaker: sessionmaker[Session] | None = None


def make_engine(url: str, *, null_pool: bool = False) -> Engine:
    connect_args = {"prepare_threshold": None, "connect_timeout": 10}
    if null_pool:  # one-shot use (migrations)
        return create_engine(normalize_db_url(url), poolclass=NullPool, connect_args=connect_args)
    return create_engine(
        normalize_db_url(url),
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=5,
        pool_recycle=300,
        connect_args=connect_args,
    )


def init_db(url: str | None = None) -> Engine:
    """(Re)initialise the global engine. Tests call this with TEST_DATABASE_URL."""
    global _engine, _sessionmaker
    if _engine is not None:
        _engine.dispose()
    _engine = make_engine(url or get_settings().database_url)
    _sessionmaker = sessionmaker(bind=_engine, expire_on_commit=False)
    return _engine


def get_engine() -> Engine:
    if _engine is None:
        init_db()
    assert _engine is not None
    return _engine


def SessionLocal() -> Session:  # noqa: N802 - conventional name
    if _sessionmaker is None:
        init_db()
    assert _sessionmaker is not None
    return _sessionmaker()


@contextmanager
def session_scope() -> Iterator[Session]:
    """Session that commits on success and rolls back on error. For jobs and startup code."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_db() -> Iterator[Session]:
    """FastAPI dependency. Routes commit explicitly."""
    session = SessionLocal()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def db_ok() -> bool:
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
