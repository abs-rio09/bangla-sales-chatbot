"""FastAPI app entry point."""
import logging

import redis
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy import text

from app.config import check_production_settings, settings
from app.db import engine
from app.dashboard import NotLoggedIn
from app.dashboard import router as dashboard_router
from app.webhook import router as webhook_router

logging.basicConfig(level=logging.INFO)

_problems = check_production_settings(settings)
if _problems:
    # Stop at start-up instead of running an unsafe server
    raise RuntimeError("Unsafe production settings: " + "; ".join(_problems))

app = FastAPI(title="Bangla Sales Chatbot")
app.include_router(webhook_router)
app.include_router(dashboard_router)
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
# Login cookie: signed with SESSION_SECRET, 7 days, not readable by JavaScript
app.add_middleware(SessionMiddleware, secret_key=settings.session_secret,
                   max_age=7 * 24 * 3600, same_site="lax", https_only=settings.cookie_secure)


@app.exception_handler(NotLoggedIn)
def _to_login(request: Request, exc: NotLoggedIn):
    return RedirectResponse("/dashboard/login", status_code=303)


@app.get("/")
def root():
    return RedirectResponse("/dashboard")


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
