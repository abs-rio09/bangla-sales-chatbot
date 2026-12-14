"""Day 2: webhook verify, signature check, and Hello reply (Send API is mocked)."""
import hashlib
import hmac
import json
import uuid

import pytest
from fastapi.testclient import TestClient

from app import messenger_api, webhook
from app.config import settings
from app.db import SessionLocal
from app.main import app
from app.models import Conversation, Message, Seller

client = TestClient(app)


@pytest.fixture
def seller():
    page_id = "page-" + uuid.uuid4().hex[:8]
    with SessionLocal() as db:
        s = Seller(name="Test Shop", email=f"{page_id}@test.local", fb_page_id=page_id,
                   page_access_token="TEST_TOKEN")
        db.add(s)
        db.commit()
        yield s
        db.delete(s)
        db.commit()


@pytest.fixture
def sent(monkeypatch):
    """Catch outgoing messages instead of calling Meta."""
    out = []
    monkeypatch.setattr(messenger_api, "send_text", lambda token, psid, text, quick_replies=None: out.append((psid, text)) or True)
    return out


def _payload(page_id, psid, text, mid=None):
    return {"object": "page", "entry": [{"id": page_id, "time": 0, "messaging": [{
        "sender": {"id": psid}, "recipient": {"id": page_id},
        "message": {"mid": mid or uuid.uuid4().hex, "text": text}}]}]}


def test_verify_ok():
    r = client.get("/webhook", params={"hub.mode": "subscribe",
                                       "hub.verify_token": settings.fb_verify_token,
                                       "hub.challenge": "12345"})
    assert r.status_code == 200 and r.text == "12345"


def test_verify_wrong_token():
    r = client.get("/webhook", params={"hub.mode": "subscribe", "hub.verify_token": "bad",
                                       "hub.challenge": "1"})
    assert r.status_code == 403


def test_signature_check(monkeypatch):
    monkeypatch.setattr(settings, "fb_app_secret", "s3cret")
    body = b'{"object":"page","entry":[]}'
    good = "sha256=" + hmac.new(b"s3cret", body, hashlib.sha256).hexdigest()
    headers = {"Content-Type": "application/json"}
    assert client.post("/webhook", content=body, headers={**headers, "X-Hub-Signature-256": good}).status_code == 200
    assert client.post("/webhook", content=body, headers={**headers, "X-Hub-Signature-256": "sha256=bad"}).status_code == 403


def test_message_gets_reply(seller, sent):
    r = client.post("/webhook", json=_payload(seller.fb_page_id, "cust-1", "hi"))
    assert r.status_code == 200
    assert len(sent) == 1 and sent[0][0] == "cust-1" and sent[0][1]
    with SessionLocal() as db:
        senders = [m.sender for m in db.query(Message).filter_by(seller_id=seller.id).order_by(Message.id)]
    assert senders == ["customer", "bot"]


def test_duplicate_mid_answered_once(seller, sent):
    p = _payload(seller.fb_page_id, "cust-2", "hi", mid="dup-" + uuid.uuid4().hex)
    client.post("/webhook", json=p)
    client.post("/webhook", json=p)
    assert len(sent) == 1


def test_unknown_page_ignored(sent):
    client.post("/webhook", json=_payload("no-such-page", "x", "hi"))
    assert sent == []


def test_bad_json_is_400():
    r = client.post("/webhook", content=b"not json", headers={"Content-Type": "application/json"})
    assert r.status_code == 400


def test_photo_hands_over_to_seller(seller, sent):
    p = _payload(seller.fb_page_id, "cust-photo", "x")
    del p["entry"][0]["messaging"][0]["message"]["text"]
    p["entry"][0]["messaging"][0]["message"]["attachments"] = [{"type": "image", "payload": {"url": "u"}}]
    client.post("/webhook", json=p)
    assert len(sent) == 1 and "টিমের কাছে" in sent[0][1]
    with SessionLocal() as db:
        conv = db.query(Conversation).filter_by(seller_id=seller.id, customer_psid="cust-photo").one()
        assert conv.status == "human"


def test_seller_reply_from_facebook_inbox_stops_bot(seller, sent):
    echo = {"object": "page", "entry": [{"id": seller.fb_page_id, "time": 0, "messaging": [{
        "sender": {"id": seller.fb_page_id}, "recipient": {"id": "cust-echo"},
        "message": {"mid": uuid.uuid4().hex, "is_echo": True, "text": "ji apu bolen"}}]}]}
    client.post("/webhook", json=echo)
    client.post("/webhook", json=_payload(seller.fb_page_id, "cust-echo", "dam koto"))
    assert sent == []  # the seller is talking, the bot stays quiet


def test_our_own_echo_is_ignored(seller, sent):
    echo = {"object": "page", "entry": [{"id": seller.fb_page_id, "time": 0, "messaging": [{
        "sender": {"id": seller.fb_page_id}, "recipient": {"id": "cust-own"},
        "message": {"mid": uuid.uuid4().hex, "is_echo": True, "app_id": 123, "text": "bot reply"}}]}]}
    client.post("/webhook", json=echo)
    client.post("/webhook", json=_payload(seller.fb_page_id, "cust-own", "hi"))
    assert len(sent) == 1


def test_like_sticker_is_ignored(seller, sent):
    p = _payload(seller.fb_page_id, "cust-like", "x")
    m = p["entry"][0]["messaging"][0]["message"]
    del m["text"]
    m["sticker_id"] = 369239263222822
    m["attachments"] = [{"type": "image", "payload": {"url": "u", "sticker_id": 369239263222822}}]
    client.post("/webhook", json=p)
    assert sent == []
