"""Seller settings: bot on/off, offer timing, auto-return to bot."""
import uuid
from datetime import datetime, timedelta, timezone

from app.chat_manager import handle_message
from app.models import Conversation, Message
from scripts.seed_demo import DEMO_EMAIL, main as seed_demo
from app.db import SessionLocal
from app.models import Seller
from tests.test_day6_dashboard import login, two_sellers  # noqa: F401  (fixture)

import pytest


@pytest.fixture
def demo():
    seed_demo()
    db = SessionLocal()
    s = db.query(Seller).filter_by(email=DEMO_EMAIL).one()
    yield db, s
    db.close()


def test_bot_off_stays_quiet(demo):
    db, s = demo
    s.bot_enabled = False
    db.commit()
    assert handle_message(db, s, "c-" + uuid.uuid4().hex[:6], "lal kurti dam koto") is None


def test_offer_after_per_seller(demo):
    db, s = demo
    s.offer_after = 1
    db.commit()
    reply = handle_message(db, s, "c-" + uuid.uuid4().hex[:6], "lal kurti dam koto")
    assert "অফার" in reply


def test_auto_return_to_bot(demo):
    db, s = demo
    s.auto_return_hours = 2
    db.commit()
    psid = "c-" + uuid.uuid4().hex[:6]
    handle_message(db, s, psid, "human chai")
    assert handle_message(db, s, psid, "dam koto") is None  # still with the seller
    conv = db.query(Conversation).filter_by(seller_id=s.id, customer_psid=psid).one()
    # pretend the handover happened 3 hours ago
    for m in db.query(Message).filter_by(conversation_id=conv.id, sender="bot"):
        m.created_at = datetime.now(timezone.utc) - timedelta(hours=3)
    db.commit()
    assert handle_message(db, s, psid, "lal kurti dam koto") is not None  # bot is back


def test_no_auto_return_by_default(demo):
    db, s = demo
    psid = "c-" + uuid.uuid4().hex[:6]
    handle_message(db, s, psid, "human chai")
    conv = db.query(Conversation).filter_by(seller_id=s.id, customer_psid=psid).one()
    for m in db.query(Message).filter_by(conversation_id=conv.id, sender="bot"):
        m.created_at = datetime.now(timezone.utc) - timedelta(days=5)
    db.commit()
    assert handle_message(db, s, psid, "lal kurti dam koto") is None


def test_settings_page(two_sellers):  # noqa: F811
    db, a, _ = two_sellers
    c = login(a)
    r = c.post("/dashboard/settings", data={"csrf": c.csrf, "name": "New Name", "offer_after": "2",
                                            "auto_return_hours": "6"})
    assert "Saved" in r.text and "The bot is OFF" in r.text  # checkbox not sent = off
    db.expire_all()
    s = db.get(Seller, a.id)
    assert (s.name, s.bot_enabled, s.offer_after, s.auto_return_hours) == ("New Name", False, 2, 6)
    r = c.post("/dashboard/settings", data={"csrf": c.csrf, "name": "X", "offer_after": "99",
                                            "auto_return_hours": "0", "bot_enabled": "on"})
    assert "1 to 20" in r.text


def test_test_bot_works_when_bot_is_off(demo):
    db, s = demo
    s.bot_enabled = False
    db.commit()
    assert handle_message(db, s, "dashboard-test", "lal kurti dam koto", test_mode=True)
