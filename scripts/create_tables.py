"""Create the pgvector extension and all tables.

Run from the project folder:  python -m scripts.create_tables
Safe to run again: it skips tables that already exist.
"""
from sqlalchemy import inspect, text

from app import models  # noqa: F401  (import so Base knows every table)
from app.db import Base, engine


def main() -> None:
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(engine)

    tables = sorted(inspect(engine).get_table_names())
    print("Tables:", ", ".join(tables))


if __name__ == "__main__":
    main()
