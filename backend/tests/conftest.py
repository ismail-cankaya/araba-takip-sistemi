import os
from pathlib import Path

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

ADMIN_URL = os.environ.get("TEST_ADMIN_URL", "postgresql://araba:araba@127.0.0.1:5433/araba")
TEST_DB = "araba_test"
TEST_URL = os.environ.get(
    "TEST_DATABASE_URL", f"postgresql+psycopg://araba:araba@127.0.0.1:5433/{TEST_DB}"
)
os.environ["DATABASE_URL"] = TEST_URL

BACKEND = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def engine():
    with psycopg.connect(ADMIN_URL, autocommit=True) as conn:
        conn.execute(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)")
        conn.execute(f"CREATE DATABASE {TEST_DB}")
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "alembic"))
    cfg.set_main_option("sqlalchemy.url", TEST_URL)
    command.upgrade(cfg, "head")
    eng = create_engine(TEST_URL)
    yield eng
    eng.dispose()


@pytest.fixture
def session(engine):
    """Her test kendi transaction'ında çalışır, sonunda geri alınır."""
    conn = engine.connect()
    trans = conn.begin()
    s = Session(bind=conn, join_transaction_mode="create_savepoint")
    yield s
    s.close()
    trans.rollback()
    conn.close()
