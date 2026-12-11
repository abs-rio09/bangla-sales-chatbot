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

    try:
        data = json.loads(body)
    except ValueError:
        raise HTTPException(status_code=400, detail="Bad JSON")
    if data.get("object") != "page":
        raise HTTPException(status_code=404)

    for entry in data.get("entry", []):
        page_id = entry.get("id")
        for event in entry.get("messaging", []):
            msg = event.get("message")
            if not msg or _already_seen(msg.get("mid")):
                continue  # not a message, or Meta sent the same message twice

            if msg.get("is_echo"):
                # A copy of a message the PAGE sent. Our app's own replies carry
                # our app_id. No app_id = the seller typed in the Facebook inbox.
                if not msg.get("app_id") and msg.get("text"):
                    background.add_task(process_seller_echo, page_id,
                                        event["recipient"]["id"], msg["text"])
                continue

            psid = event["sender"]["id"]
            if msg.get("sticker_id"):
                continue  # a sticker or the 👍 button: nothing to answer
            if "text" in msg:
                background.add_task(process_message, page_id, psid, msg["text"])
            elif msg.get("attachments"):
                # Photo/voice/file: the bot can't read these yet -> hand to the seller
                kinds = ",".join(a.get("type", "file") for a in msg["attachments"])
                background.add_task(process_attachment, page_id, psid, kinds)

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


def _seller_for_page(db, page_id: str) -> Seller | None:
    seller = db.query(Seller).filter_by(fb_page_id=page_id, is_active=True).first()
    if seller is None:
        log.warning("Message for unknown page %s", page_id)
    return seller


def process_message(page_id: str, psid: str, text: str) -> None:
    """Find the seller by page id, build a reply, send it."""
    # Imported here to avoid a circular import (chat_manager uses the DB models)
    from app.chat_manager import handle_message, suggestions

    try:
        with SessionLocal() as db:
            seller = _seller_for_page(db, page_id)
            if seller is None:
                return
            reply = handle_message(db, seller, psid, text)
            if reply and seller.page_access_token:
                messenger_api.send_text(seller.page_access_token, psid, reply,
                                        quick_replies=suggestions(db, seller, psid))
    except Exception:
        log.exception("Failed to process message for page %s", page_id)


def process_attachment(page_id: str, psid: str, kinds: str) -> None:
    from app.chat_manager import handle_attachment

    try:
        with SessionLocal() as db:
            seller = _seller_for_page(db, page_id)
            if seller is None:
                return
            reply = handle_attachment(db, seller, psid, kinds)
            if reply and seller.page_access_token:
                messenger_api.send_text(seller.page_access_token, psid, reply)
    except Exception:
        log.exception("Failed to process attachment for page %s", page_id)


def process_seller_echo(page_id: str, psid: str, text: str) -> None:
    from app.chat_manager import handle_seller_message

    try:
        with SessionLocal() as db:
            seller = _seller_for_page(db, page_id)
            if seller is not None:
                handle_seller_message(db, seller, psid, text)
    except Exception:
        log.exception("Failed to process seller echo for page %s", page_id)
