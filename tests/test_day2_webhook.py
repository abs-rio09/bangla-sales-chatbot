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
from app.models import Message, Seller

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
    monkeypatch.setattr(messenger_api, "send_text", lambda token, psid, text: out.append((psid, text)) or True)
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
