"""Shared test database.

Tests use an in-memory SQLite database by default, so they run anywhere with
no setup. Set TEST_DATABASE_URL to run them against PostgreSQL instead (CI
does this), which catches PostgreSQL-only bugs like row-locking errors.
"""

import os

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, normalize_database_url

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "")


@pytest.fixture(scope="session")
def db_engine() -> Engine:
    if TEST_DATABASE_URL:
        engine = create_engine(normalize_database_url(TEST_DATABASE_URL))
    else:
        engine = create_engine(
            "sqlite+pysqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
    yield engine
    engine.dispose()


@pytest.fixture()
def db_session(db_engine: Engine):
    """A fresh, empty database for each test."""
    Base.metadata.drop_all(db_engine)
    Base.metadata.create_all(db_engine)
    session: Session = sessionmaker(bind=db_engine, autocommit=False, autoflush=False)()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(db_engine)
