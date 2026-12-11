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


# ---------- experiment 7 ----------

def test_color_follow_up_about_last_product(shop):
    _, yes, no = chat(shop, "orna ache?", "kalo ta ache?", "সবুজ আছে?")
    assert "Chiffon Orna" in yes and "আছে ✅" in yes
    assert "নেই" in no and "যে কালারগুলো আছে" in no


@pytest.mark.parametrize("first,follow,must", [
    ("borka er dam koto?", "58 hobe?", "58 সাইজ আছে"),
    ("Is the blue kurti available in L?", "what about S?", "not available in size S"),
])
def test_size_follow_up_without_the_word_size(shop, first, follow, must):
    _, r = chat(shop, first, follow)
    assert must in r


def test_size_question_with_no_product_gets_size_chart(shop):
    (r,) = chat(shop, "মাপ জানাবেন")
    assert "সাইজ চার্ট" in r


def test_how_to_order(shop):
    (r,) = chat(shop, "how do i buy")
    assert "To order" in r


def test_picture_question_about_a_product_is_the_picture_faq(shop):
    (r,) = chat(shop, "hijab er real pic ache?")
    assert "ছবির মতোই" in r


def test_thik_ache_is_okay_not_a_stock_question(shop):
    _, r = chat(shop, "lal kurti dam koto", "thik ache")
    assert "আর কিছু জানতে" in r and "স্টকে" not in r


@pytest.mark.parametrize("text", ["saudi arab e pathano jabe?", "uk te delivery hobe?"])
def test_only_faq_with_the_topic_word_is_trusted(shop, text):
    (r,) = chat(shop, text)
    assert "বাংলাদেশের ভিতরে" in r


def test_size_follow_up_does_not_start_a_search(shop):
    _, _, r = chat(shop, "kurti dekhan", "2 number ta", "size ki ki ache")
    assert "Blue Linen Kurti" in r and "আমাদের কাছে আছে" not in r


# ---------- quick-reply buttons ----------

def _chips(shop, *messages):
    from app.chat_manager import suggestions
    db, seller = shop
    psid = "chip-" + uuid.uuid4().hex[:8]
    for m in messages:
        handle_message(db, seller, psid, m)
    return suggestions(db, seller, psid), psid


@pytest.mark.parametrize("first,lang_chips", [
    ("lal kurti dam koto", ["সাইজ", "কালার", "ডেলিভারি চার্জ"]),
    ("How much is the jamdani saree?", ["Size", "Color", "Delivery charge"]),
    ("hi", ["Show collection", "Delivery charge", "Payment"]),
    ("আসসালামু আলাইকুম", ["কালেকশন দেখান", "ডেলিভারি চার্জ", "পেমেন্ট"]),
])
def test_buttons_and_every_button_gets_a_real_answer(shop, first, lang_chips):
    chips, psid = _chips(shop, first)
    assert chips == lang_chips
    db, seller = shop
    for c in chips:  # each tap is a normal message from the customer
        r = chat(shop, first, c)[1]
        assert not any(h in r for h in HANDOVER), (c, r)
        assert "আর কী জানতে" not in r and "What else would" not in r, (c, r)


def test_no_buttons_after_handover(shop):
    chips, _ = _chips(shop, "human chai")
    assert chips == []


def test_quick_replies_go_to_messenger(monkeypatch):
    from app import messenger_api
    seen = {}

    class R:
        status_code = 200

    monkeypatch.setattr(messenger_api._client, "post", lambda url, params, json: seen.update(json) or R())
    assert messenger_api.send_text("tok", "psid1", "hi", quick_replies=["সাইজ", "x" * 30])
    q = seen["message"]["quick_replies"]
    assert q[0] == {"content_type": "text", "title": "সাইজ", "payload": "সাইজ"} and len(q[1]["title"]) == 20


def test_pick_from_list_after_an_offer_question(shop):
    *_, r = chat(shop, "how much three piece set Price?", "give some offer information", "2")
    assert "Pink Three-Piece Set" in r


def test_naming_another_product_closes_the_list(shop):
    *_, r = chat(shop, "kurti dekhan", "hijab koto?", "2")
    assert "Blue Linen Kurti" not in r
