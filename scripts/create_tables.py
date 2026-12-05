"""Create the pgvector extension and all tables.

Run from the project folder:
  python -m scripts.create_tables          # create missing tables (safe)
  python -m scripts.create_tables --reset  # DELETE all tables and data, then create again
"""
import sys

from sqlalchemy import inspect, text

from app import models  # noqa: F401  (import so Base knows every table)
from app.db import Base, engine


def main() -> None:
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    if "--reset" in sys.argv:
        Base.metadata.drop_all(engine)
        print("All tables dropped.")
    Base.metadata.create_all(engine)

    tables = sorted(inspect(engine).get_table_names())
    print("Tables:", ", ".join(tables))


if __name__ == "__main__":
    main()
