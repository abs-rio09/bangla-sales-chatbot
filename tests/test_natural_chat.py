"""Natural chat: follow-ups use the chat's memory, the language stays, replies are friendly.

These are the problems seen in the "Test the bot" page on 2026-12-10.
"""
import uuid

import pytest

from app.chat_manager import get_conversation, handle_message
from app.db import SessionLocal
from app.models import Seller
from scripts.seed_demo import DEMO_EMAIL, main as seed_demo

HANDOVER = ("টিমের কাছে", "our team")


@pytest.fixture(scope="module")
def shop():
    seed_demo()
    db = SessionLocal()
    yield db, db.query(Seller).filter_by(email=DEMO_EMAIL).first()
    db.close()


def chat(shop, *messages):
    db, seller = shop
    psid = "nat-" + uuid.uuid4().hex[:8]
    out = []
    for m in messages:
        conv = get_conversation(db, seller, psid)
        conv.status = "bot"  # like the dashboard test chat: keep talking after a handover
        db.commit()
        out.append(handle_message(db, seller, psid, m) or "")
    return out


def test_offer_question_lists_all_offers(shop):
    (r,) = chat(shop, "give some offer information")
    assert "Free delivery" in r and "2 kurtis" in r


@pytest.mark.parametrize("follow_up", ["ar", "another offer", "only one offer?"])
def test_another_offer_says_these_are_all(shop, follow_up):
    r1, r2 = chat(shop, "give some offer information", follow_up)
    assert not any(h in r2 for h in HANDOVER)
    assert "just these 2 offers" in r2          # English chat stays English


def test_short_more_with_no_topic_asks_instead_of_handover(shop):
    (r,) = chat(shop, "ar")
    assert not any(h in r for h in HANDOVER)
    assert "আর কী জানতে চান" in r


def test_more_after_a_product_gives_full_details(shop):
    _, r = chat(shop, "lal kurti dam koto", "ar?")
    assert "Red Cotton Kurti" in r and "সাইজ" in r and "কালার" in r


def test_pick_from_list_by_number(shop):
    r1, r2, r3 = chat(shop, "kurti dekhan", "2 number tar dam koto?", "১ নম্বরটা")
    assert "1. Red Cotton Kurti" in r1
    assert "Blue Linen Kurti" in r2 and "1,450" in r2
    assert "Red Cotton Kurti" in r3


def test_more_after_list_shows_more_or_says_thats_all(shop):
    _, r = chat(shop, "saree dekhan", "ar dekhan")
    assert not any(h in r for h in HANDOVER)


def test_english_chat_stays_english_on_short_fillers(shop):
    _, r = chat(shop, "How much is the jamdani saree?", "thanks")
    assert "Thank you" in r


def test_bangla_script_still_switches_language(shop):
    _, r = chat(shop, "How much is the jamdani saree?", "ধন্যবাদ")
    assert "ধন্যবাদ!" in r


def test_reply_is_a_sentence_with_a_follow_up_question(shop):
    (r,) = chat(shop, "How much is the jamdani saree?")
    assert r.startswith("The Jamdani Saree is 4,500 Taka")
    assert r.rstrip().endswith("?")


def test_follow_up_wording_varies(shop):
    r = chat(shop, "lal kurti dam koto", "blue kurti dam koto")
    assert r[0].splitlines()[-1] != r[1].splitlines()[-1]


def test_missing_size_lists_the_sizes_we_have(shop):
    (r,) = chat(shop, "red kurti xxl size ache?")
    assert "XXL সাইজ নেই" in r and "S, M, L, XL" in r


def test_no_offer_in_first_reply(shop):
    (r,) = chat(shop, "lal kurti dam koto")
    assert "অফার" not in r
