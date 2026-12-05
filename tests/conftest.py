"""Shared test setup: a clean database for each test run."""
import pytest

from app.db import SessionLocal
from scripts.create_tables import main as create_tables


@pytest.fixture(scope="session", autouse=True)
def _tables():
    create_tables()


@pytest.fixture
def db():
    session = SessionLocal()
    yield session
    session.rollback()
    session.close()
