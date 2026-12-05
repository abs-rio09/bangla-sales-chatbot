"""FastAPI app. Day 1: only the /health check."""
import redis
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.config import settings
from app.db import engine

app = FastAPI(title="Bangla Sales Chatbot")


@app.get("/health")
def health():
    """Check that the database and Redis are reachable."""
    result = {"status": "ok", "database": "ok", "redis": "ok"}

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        result["database"] = "down"

    try:
        redis.Redis.from_url(settings.redis_url, socket_timeout=2).ping()
    except Exception:
        result["redis"] = "down"

    if "down" in result.values():
        result["status"] = "error"
        return JSONResponse(result, status_code=503)
    return result
