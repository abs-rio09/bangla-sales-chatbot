"""Create or update all tables, using the migrations in migrations/ (Alembic).

Run from the project folder:
  python -m scripts.create_tables          # create or update tables (safe, keeps data)
  python -m scripts.create_tables --reset  # DELETE all tables and data, then create again

After you change app/models.py, make a new migration:
  alembic revision --autogenerate -m "what changed"
then run this script again.
"""
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text

from app import models  # noqa: F401  (import so Base knows every table)
from app.db import Base, engine

ALEMBIC_INI = Path(__file__).resolve().parent.parent / "alembic.ini"


def main() -> None:
    reset = "--reset" in sys.argv
    tables = set(inspect(engine).get_table_names())

    if reset:
        with engine.begin() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        Base.metadata.drop_all(engine)
        with engine.begin() as conn:
            conn.execute(text("DROP TABLE IF EXISTS alembic_version"))
        print("All tables dropped.")
    elif tables and "alembic_version" not in tables:
        # Tables made by an older version of this script (before migrations)
        print("These tables were made before migrations were added.")
        print("They hold only test data, so run:  python -m scripts.create_tables --reset")
        sys.exit(1)

    command.upgrade(Config(str(ALEMBIC_INI)), "head")
    tables = sorted(t for t in inspect(engine).get_table_names() if t != "alembic_version")
    print("Tables:", ", ".join(tables))


if __name__ == "__main__":
    main()
