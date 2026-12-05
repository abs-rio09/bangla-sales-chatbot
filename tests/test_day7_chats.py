"""Day 7: the 30 test chats (Bangla, Banglish, English) as a pytest."""
import uuid

import pytest

from app.chat_manager import handle_message
from app.db import SessionLocal
from app.models import Seller
from scripts.seed_demo import DEMO_EMAIL, main as seed_demo
from scripts.test_chats import CASES


@pytest.fixture(scope="module")
def shop():
    seed_demo()
    db = SessionLocal()
    yield db, db.query(Seller).filter_by(email=DEMO_EMAIL).first()
    db.close()


@pytest.mark.parametrize("question,must_have", CASES)
def test_chat(shop, question, must_have):
    db, seller = shop
    reply = handle_message(db, seller, "t-" + uuid.uuid4().hex[:8], question)
    assert must_have in reply, reply


def test_production_settings_check():
    from app.config import Settings, check_production_settings
    bad = Settings(app_env="production", session_secret="change-me-session-secret",
                   fb_app_secret="", cookie_secure=False, _env_file=None)
    assert len(check_production_settings(bad)) == 5
    good = Settings(app_env="production", session_secret="x" * 64, fb_app_secret="abc",
                    fb_verify_token="my-token", cookie_secure=True, token_key="k", _env_file=None)
    assert check_production_settings(good) == []
