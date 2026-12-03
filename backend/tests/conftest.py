"""Test fixtures. The schema is built by running the REAL Alembic migration
(not Base.metadata.create_all), so the tests verify the migration itself."""
import os
from contextlib import contextmanager
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import Base

BACKEND_DIR = Path(__file__).resolve().parents[1]


def get_test_url() -> str:
    url = os.environ.get("TEST_DATABASE_URL") or get_settings().test_database_url
    if not url:
        pytest.exit("TEST_DATABASE_URL is not set (see .env.example).", returncode=2)
    # Safety net: these tests DROP the public schema. Never run them on a real DB.
    if not (make_url(url).database or "").endswith("_test"):
        pytest.exit("Refusing to run: test database name must end with '_test'.", returncode=2)
    return url


def alembic_config(url: str) -> Config:
    cfg = Config()
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    return cfg


def reset_schema(engine) -> None:
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE"))
        conn.execute(text("CREATE SCHEMA public"))


@pytest.fixture(scope="session")
def test_url() -> str:
    return get_test_url()


@pytest.fixture(scope="session")
def engine(test_url):
    eng = create_engine(test_url)
    reset_schema(eng)
    command.upgrade(alembic_config(test_url), "head")
    yield eng
    eng.dispose()


@pytest.fixture
def session(engine):
    sess = Session(engine)
    yield sess
    sess.rollback()
    sess.close()
    tables = ", ".join(t.name for t in Base.metadata.sorted_tables)
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE TABLE {tables} RESTART IDENTITY CASCADE"))


@contextmanager
def violates(session: Session, constraint_name: str):
    """Assert that the enclosed DB operation is rejected by EXACTLY this constraint.

    Checking the constraint name prevents a test passing because of some unrelated
    error. The operation runs inside a SAVEPOINT, so only the failing statement is
    rolled back and rows created earlier in the same test remain usable.
    """
    nested = session.begin_nested()
    try:
        yield
        session.flush()
    except IntegrityError as exc:
        nested.rollback()
        got = getattr(exc.orig.diag, "constraint_name", None)
        assert got == constraint_name, f"expected {constraint_name}, got {got}: {exc.orig}"
    else:
        nested.rollback()
        raise AssertionError(f"no IntegrityError raised; expected {constraint_name}")
