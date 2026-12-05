"""Messenger webhook (Day 2).

GET  /webhook : Meta checks our verify token once, when you set up the webhook.
POST /webhook : Meta sends customer messages here. We answer 200 fast, then
                process each message in the background.
"""
import json
import logging

import redis
from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse

from app import messenger_api
from app.config import settings
from app.db import SessionLocal
from app.models import Seller

log = logging.getLogger(__name__)
router = APIRouter()

_redis = redis.Redis.from_url(settings.redis_url, socket_timeout=2)


@router.get("/webhook")
def verify_webhook(
    mode: str = Query(None, alias="hub.mode"),
    token: str = Query(None, alias="hub.verify_token"),
    challenge: str = Query(None, alias="hub.challenge"),
):
    if mode == "subscribe" and token == settings.fb_verify_token:
        return PlainTextResponse(challenge)  # Meta expects the challenge back as plain text
    raise HTTPException(status_code=403, detail="Verification failed")


@router.post("/webhook")
async def receive_webhook(request: Request, background: BackgroundTasks):
    body = await request.body()
    if not messenger_api.verify_signature(body, request.headers.get("X-Hub-Signature-256")):
        raise HTTPException(status_code=403, detail="Bad signature")

    data = json.loads(body)
    if data.get("object") != "page":
        raise HTTPException(status_code=404)

    for entry in data.get("entry", []):
        page_id = entry.get("id")
        for event in entry.get("messaging", []):
            msg = event.get("message")
            # Only plain customer text for now. Skip echoes (our own replies).
            if not msg or msg.get("is_echo") or "text" not in msg:
                continue
            if _already_seen(msg.get("mid")):
                continue  # Meta can send the same message twice
            background.add_task(process_message, page_id, event["sender"]["id"], msg["text"])

    return {"status": "received"}  # Meta needs a 200 quickly


def _already_seen(mid: str | None) -> bool:
    """Remember message ids in Redis for 1 day so retries are not answered twice."""
    if not mid:
        return False
    try:
        # SET NX: only succeeds the first time this mid is stored
        return not _redis.set(f"mid:{mid}", 1, nx=True, ex=86400)
    except redis.RedisError:
        return False  # if Redis is down, still answer


def process_message(page_id: str, psid: str, text: str) -> None:
    """Find the seller by page id, build a reply, send it."""
    # Imported here to avoid a circular import (chat_manager uses the DB models)
    from app.chat_manager import handle_message

    with SessionLocal() as db:
        seller = db.query(Seller).filter_by(fb_page_id=page_id, is_active=True).first()
        if seller is None:
            log.warning("Message for unknown page %s", page_id)
            return
        reply = handle_message(db, seller, psid, text)
        if reply and seller.page_access_token:
            messenger_api.send_text(seller.page_access_token, psid, reply)
