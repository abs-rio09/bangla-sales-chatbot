"""Database connection: engine, session and the Base class for all models."""
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings

# pool_pre_ping: check the connection is alive before using it
engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    """All table classes inherit from this."""


def get_db():
    """FastAPI dependency: open one session per request, then close it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
