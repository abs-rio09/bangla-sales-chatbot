"""FAQ library (experiment 5): templates, safe import, and the new topic rules."""
import uuid

from app.faq_library import LIBRARY, has_blanks
from app.models import FAQ, Seller
from app.nlp.intents import detect_intents
from app.nlp.normalizer import normalize
from scripts.faq_library import import_rows, merge_keywords


def test_every_library_answer_is_a_template_or_generic():
    # each topic has a question, both answers and many keywords
    for t in LIBRARY:
        assert t["question"] and t["answer_bn"] and t["answer_en"]
        assert len(t["keywords"].split(",")) >= 4


def test_has_blanks():
    assert has_blanks("ঢাকার ভিতরে: [ ] টাকা")
    assert has_blanks("S: __")
    assert not has_blanks("ঢাকার ভিতরে: 60 টাকা")


def test_merge_keywords_drops_repeats():
    assert merge_keywords("a, b", "b, c,") == "a, b, c"


def _seller(db):
    s = Seller(name="Lib test", email=f"lib-{uuid.uuid4().hex[:8]}@t.local", password_hash="x")
    db.add(s)
    db.flush()
    return s


def test_import_skips_unfilled_and_merges_existing(db):
    s = _seller(db)
    db.add(FAQ(seller_id=s.id, question="How can I pay?", answer_bn="বিকাশ", answer_en="bKash",
               keywords="bkash"))
    db.flush()
    rows = [
        {"question": "How can I pay?", "answer_bn": "x", "answer_en": "x", "keywords": "bkash, nagad"},
        {"question": "What is your phone number?", "answer_bn": "ফোন: [ ]", "answer_en": "Phone: [ ]",
         "keywords": "phone"},
        {"question": "Do you deliver outside Bangladesh?", "answer_bn": "না", "answer_en": "No",
         "keywords": "bidesh"},
    ]
    r = import_rows(db, s.id, rows)
    assert r["added"] == 1 and r["merged"] == 1 and len(r["skipped"]) == 1
    pay = db.query(FAQ).filter_by(seller_id=s.id, question="How can I pay?").one()
    assert pay.answer_bn == "বিকাশ"  # seller's own answer kept
    assert pay.keywords == "bkash, nagad"
    assert db.query(FAQ).filter_by(seller_id=s.id, question="What is your phone number?").count() == 0


def test_specific_topic_beats_general():
    assert "abroad" in detect_intents("uk te delivery hobe?")
    assert "delivery" not in detect_intents("uk te delivery hobe?")
    assert "check" in detect_intents("parcel khule dekhe taka dibo")
    assert "payment" not in detect_intents("parcel khule dekhe taka dibo")


def test_payment_or_order_number_is_not_shop_phone():
    assert "contact" not in detect_intents("bikash number den")
    assert "contact" not in detect_intents("phone e order korte chai")
    assert "contact" in detect_intents("apnader phone number ta din")


def test_cancel_and_wrong_item_go_to_seller():
    assert "order_issue" in detect_intents("order cancel korte chai")
    assert "order_issue" in detect_intents("vul product pathiyechen")


def test_new_banglish_words():
    assert normalize("bikash") == "বিকাশ"
    assert normalize("parcel khule") == "পার্সেল খুলে"
    assert normalize("korle") == "করলে"
