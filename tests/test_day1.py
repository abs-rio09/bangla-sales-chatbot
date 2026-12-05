"""Day 1 'done' check: /health is OK and all tables exist.
Needs Docker running (docker compose up -d) and tables created.
Run:  pytest -v
"""
from fastapi.testclient import TestClient
from sqlalchemy import inspect

from app.db import engine
from app.main import app

EXPECTED_TABLES = {
    "sellers", "products", "product_images", "faqs",
    "offers", "conversations", "messages",
}


def test_health_ok():
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_all_tables_exist():
    tables = set(inspect(engine).get_table_names())
    assert EXPECTED_TABLES <= tables


def test_every_table_has_seller_id():
    """Multi-tenant rule: each table (except sellers) has seller_id."""
    insp = inspect(engine)
    for table in EXPECTED_TABLES - {"sellers"}:
        columns = {c["name"] for c in insp.get_columns(table)}
        assert "seller_id" in columns, f"{table} has no seller_id"
