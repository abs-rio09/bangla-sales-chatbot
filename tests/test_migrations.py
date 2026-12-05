"""The migrations must create exactly the tables in app/models.py."""
from pathlib import Path

from alembic import command
from alembic.config import Config


def test_models_match_migrations():
    cfg = Config(str(Path(__file__).resolve().parent.parent / "alembic.ini"))
    # Raises if app/models.py has changes that no migration covers
    command.check(cfg)
