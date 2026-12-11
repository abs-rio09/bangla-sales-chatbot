"""Day 4 + 5: matcher, reply builder and chat manager, using the demo shop.

The demo shop is (re)created by scripts.seed_demo.
"""
import uuid

import pytest

from app.chat_manager import handle_message
from app.db import SessionLocal
from app.models import Conversation, Seller
from scripts.seed_demo import DEMO_EMAIL, main as seed_demo


@pytest.fixture(scope="module")
def shop():
    seed_demo()
    db = SessionLocal()
    seller = db.query(Seller).filter_by(email=DEMO_EMAIL).first()
    yield db, seller
    db.close()


def chat(shop, *messages):
    """Send messages in one new chat; return the list of bot replies."""
    db, seller = shop
    psid = "test-" + uuid.uuid4().hex[:8]
    return [handle_message(db, seller, psid, m) for m in messages], psid


# ---------- Day 4: correct short answers ----------

@pytest.mark.parametrize("question,must_have", [
    ("lal kurti dam koto", ["Red Cotton Kurti", "দাম: 1,250 টাকা"]),
    ("লাল কুর্তি দাম কত", ["দাম: 1,250 টাকা"]),
    ("How much is the jamdani saree?", ["Jamdani Saree is 4,500 Taka"]),
    ("red kurti size ki ki ache", ["সাইজ: S, M, L, XL"]),
    ("black kurti ache?", ["এখন স্টকে নেই"]),
    ("Is the blue linen kurti in stock?", ["is in stock"]),
    ("delivery charge koto dhakar baire", ["ঢাকার বাইরে: 120 টাকা"]),
    ("What is the delivery charge?", ["Outside Dhaka: 120 Taka"]),
    ("kobe pabo", ["1-2 দিন"]),
    ("return policy ki?", ["3 দিনের মধ্যে"]),
    ("cash on delivery ache?", ["ক্যাশ অন ডেলিভারি আছে"]),
    ("hijab koto?", ["দাম: 350 টাকা"]),
    ("nagad e payment kora jay?", ["বিকাশ, নগদ"]),
    ("exchange kora jabe?", ["3 দিনের মধ্যে"]),
])

def test_answers(shop, question, must_have):
    (reply,), _ = chat(shop, question)
    for text in must_have:
        assert text in reply, reply


@pytest.mark.parametrize("text", ["wholesale e nite chai", "amar order ta koi?",
                                  "parcel damaged", "refund chai"])
def test_business_and_order_problems_go_to_seller(shop, text):
    (reply,), _ = chat(shop, text)
    assert "টিমের কাছে" in reply or "our team" in reply


def test_policy_question_does_not_list_products(shop):
    (reply,), _ = chat(shop, "ki ki payment method ache")
    assert "আমাদের কাছে আছে" not in reply and "বিকাশ" in reply


def test_reply_is_short(shop):
    (reply,), _ = chat(shop, "lal kurti dam koto")
    assert len(reply.splitlines()) <= 4  # only what was asked


def test_english_question_gets_english_reply(shop):
    (reply,), _ = chat(shop, "What is the price of the red cotton kurti?")
    assert "1,250 Taka" in reply and "দাম" not in reply


def test_banglish_question_gets_bangla_reply(shop):
    (reply,), _ = chat(shop, "hijab er dam koto")
    assert "দাম" in reply and "dam" not in reply


def test_many_matches_asks_which(shop):
    (reply,), _ = chat(shop, "saree ache?")
    assert "Jamdani Saree" in reply and "Katan Silk Saree" in reply
    assert "কোন প্রোডাক্ট" in reply


def test_search_under_price(shop):
    (reply,), _ = chat(shop, "1000 takar niche ki ache")
    assert "Cotton Hijab" in reply and "Saree" not in reply


def test_greeting(shop):
    (reply,), _ = chat(shop, "Assalamualaikum")
    assert "ওয়ালাইকুম আসসালাম" in reply


def test_casual_tone_gets_friendly_opener(shop):
    (reply,), _ = chat(shop, "hijab koto apu?")
    assert reply.startswith("জি 😊")


# ---------- Day 5: memory, offers later, handover ----------

def test_follow_up_uses_last_product(shop):
    (r1, r2, r3), _ = chat(shop, "lal kurti dam koto", "ar onno color ache?", "L size ache?")
    assert "কালার: লাল, মেরুন" in r2
    assert "L সাইজ আছে" in r3


def test_no_offer_in_first_replies(shop):
    replies, _ = chat(shop, "lal kurti dam koto", "ar onno color ache?")
    assert all("অফার" not in r for r in replies)


def test_offer_after_a_few_questions(shop):
    replies, _ = chat(shop, "lal kurti dam koto", "ar onno color ache?", "delivery charge koto?",
                      "kobe pabo")
    assert "অফার" in replies[2]                      # 3rd answered question
    assert "কুর্তি" in replies[2]                    # the kurti's own offer first
    assert "অফার" not in replies[3]                  # only once per chat


def test_greeting_does_not_count_for_offer(shop):
    replies, _ = chat(shop, "hi", "hello", "lal kurti dam koto")
    assert all("Offer" not in r and "অফার" not in r for r in replies)


def test_asked_offer_is_answered_at_once(shop):
    (reply,), _ = chat(shop, "offer ache?")
    assert "অফার" in reply


def test_human_chai_hands_over_and_bot_goes_quiet(shop):
    db, _ = shop
    (r1,), psid = chat(shop, "human chai")
    assert "টিমের কাছে পাঠিয়েছি" in r1
    conv = db.query(Conversation).filter_by(customer_psid=psid).first()
    assert conv.status == "human"
    db, seller = shop
    assert handle_message(db, seller, psid, "dam koto") is None  # bot stays quiet


def test_low_confidence_hands_over(shop):
    db, seller = shop
    (reply,), psid = chat(shop, "weather kemon aj")
    assert "টিমের কাছে" in reply
    assert db.query(Conversation).filter_by(customer_psid=psid).first().status == "human"


def test_short_message_keeps_chat_language(shop):
    (r1, r2), _ = chat(shop, "lal kurti dam koto", "ok")
    assert "আর কিছু" in r2


def test_sellers_do_not_see_each_others_products(shop):
    """Multi-tenant: a new empty seller must not answer with the demo products."""
    db, _ = shop
    other = Seller(name="Other", email=f"other-{uuid.uuid4().hex[:6]}@x.local")
    db.add(other)
    db.commit()
    try:
        reply = handle_message(db, other, "p1", "lal kurti dam koto")
        assert "Red Cotton Kurti" not in reply
    finally:
        db.delete(other)
        db.commit()


def test_short_clear_bangla_message_is_not_overridden(shop):
    (r1, r2), _ = chat(shop, "What is the price of the red cotton kurti?", "দাম কত?")
    assert "Taka" in r1 and "দাম" in r2


def test_waiting_chat_moves_to_top(shop):
    db, seller = shop
    (r1,), psid = chat(shop, "human chai")
    conv = db.query(Conversation).filter_by(customer_psid=psid).one()
    before = conv.updated_at
    import time
    time.sleep(0.05)
    handle_message(db, seller, psid, "hello?")
    db.refresh(conv)
    assert conv.updated_at > before


def test_keyword_match_is_whole_word():
    from app.matcher import _word_in
    assert _word_in("red", {"red", "kurti"})
    assert not _word_in("red", {"covered"})
    assert _word_in("saree", {"sarees"})
