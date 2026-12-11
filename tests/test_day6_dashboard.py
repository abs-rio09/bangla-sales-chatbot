"""Day 6: dashboard login, products/FAQs/offers, handover chats, seller isolation."""
import re
import uuid

import pytest
from fastapi.testclient import TestClient

from app import messenger_api
from app.chat_manager import handle_message
from app.db import SessionLocal
from app.main import app
from app.models import FAQ, Conversation, Message, Product, Seller
from app.security import hash_password


def make_seller(db, name):
    s = Seller(name=name, email=f"{uuid.uuid4().hex[:8]}@shop.local",
               password_hash=hash_password("pass1234"), page_access_token="TOKEN")
    db.add(s)
    db.commit()
    return s


@pytest.fixture
def two_sellers():
    db = SessionLocal()
    a, b = make_seller(db, "Shop A"), make_seller(db, "Shop B")
    yield db, a, b
    db.rollback()
    for s in (a, b):
        db.delete(db.merge(s))
    db.commit()
    db.close()


def login(seller) -> TestClient:
    c = TestClient(app)
    page = c.get("/dashboard/login").text
    token = re.search(r'name="csrf" value="([^"]+)"', page).group(1)
    r = c.post("/dashboard/login", data={"email": seller.email, "password": "pass1234", "csrf": token},
               follow_redirects=False)
    assert r.status_code == 303
    # login starts a fresh session with a new form token: read it from a page
    c.csrf = re.search(r'name="csrf" value="([^"]+)"', c.get("/dashboard").text).group(1)
    return c


def test_dashboard_needs_login():
    r = TestClient(app).get("/dashboard/products", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/dashboard/login"


def test_wrong_password(two_sellers):
    _, a, _ = two_sellers
    c = TestClient(app)
    token = re.search(r'name="csrf" value="([^"]+)"', c.get("/dashboard/login").text).group(1)
    r = c.post("/dashboard/login", data={"email": a.email, "password": "nope", "csrf": token})
    assert "Wrong email or password" in r.text


def test_post_without_csrf_is_refused(two_sellers):
    _, a, _ = two_sellers
    c = login(a)
    r = c.post("/dashboard/products/save", data={"name": "X", "price": "1", "stock": "1"})
    assert r.status_code == 403


def test_add_product_and_bot_answers(two_sellers):
    db, a, _ = two_sellers
    c = login(a)
    r = c.post("/dashboard/products/save", data={
        "csrf": c.csrf, "name": "Yellow Silk Kurti", "category": "kurti", "price": "1800",
        "sizes": "M,L", "colors": "Yellow", "stock": "4", "keywords": "holud kurti", "is_active": "on",
    }, follow_redirects=False)
    assert r.status_code == 303
    assert "Yellow Silk Kurti" in c.get("/dashboard/products").text
    reply = handle_message(db, a, "cust-" + uuid.uuid4().hex[:6], "holud kurti dam koto")
    assert "1,800" in reply


def test_new_faq_is_answered_by_bot(two_sellers):
    """Day 6 'done when': a new FAQ added in the dashboard is answered by the bot."""
    db, a, _ = two_sellers
    c = login(a)
    c.post("/dashboard/faqs/save", data={
        "csrf": c.csrf, "question": "Do you have gift wrapping?",
        "keywords": "gift wrap, gift packing, gift box ache, গিফট র‍্যাপ",
        "answer_bn": "জি, 50 টাকায় গিফট র‍্যাপ করা হয়।", "answer_en": "Yes, gift wrap costs 50 Taka.",
    })
    reply = handle_message(db, a, "cust-" + uuid.uuid4().hex[:6], "gift wrap ache?")
    assert "গিফট র‍্যাপ" in reply


def test_bad_form_shows_error(two_sellers):
    _, a, _ = two_sellers
    c = login(a)
    r = c.post("/dashboard/products/save", data={"csrf": c.csrf, "name": "X", "price": "abc", "stock": "1"})
    assert "must be a whole number" in r.text


def test_seller_cannot_see_or_edit_other_sellers_data(two_sellers):
    db, a, b = two_sellers
    p = Product(seller_id=b.id, name="B Secret Saree", price=999, stock=1)
    db.add(p)
    db.commit()
    c = login(a)
    assert "B Secret Saree" not in c.get("/dashboard/products").text
    assert c.get(f"/dashboard/products/{p.id}/edit").status_code == 404
    r = c.post("/dashboard/products/save", data={"csrf": c.csrf, "item_id": str(p.id),
                                                 "name": "hacked", "price": "1", "stock": "1"})
    assert r.status_code == 404
    assert c.post(f"/dashboard/products/{p.id}/delete", data={"csrf": c.csrf}).status_code == 404


def test_handover_chat_reply_and_give_back(two_sellers, monkeypatch):
    db, a, _ = two_sellers
    sent = []
    monkeypatch.setattr(messenger_api, "send_text", lambda t, psid, text: sent.append(text) or True)
    psid = "cust-" + uuid.uuid4().hex[:6]
    handle_message(db, a, psid, "human chai")
    conv = db.query(Conversation).filter_by(seller_id=a.id, customer_psid=psid).one()
    assert conv.status == "human"

    c = login(a)
    assert "🙋" in c.get("/dashboard/chats/all").text
    c.post(f"/dashboard/chats/{conv.id}/reply", data={"csrf": c.csrf, "text": "Ji apu, bolen"})
    assert sent == ["Ji apu, bolen"]
    db.expire_all()
    assert db.query(Message).filter_by(conversation_id=conv.id, sender="seller").count() == 1

    c.post(f"/dashboard/chats/{conv.id}/status", data={"csrf": c.csrf, "status": "bot"})
    db.expire_all()
    assert db.get(Conversation, conv.id).status == "bot"


def test_offer_cannot_link_other_sellers_product(two_sellers):
    db, a, b = two_sellers
    p = Product(seller_id=b.id, name="B item", price=1, stock=1)
    db.add(p)
    db.commit()
    c = login(a)
    r = c.post("/dashboard/offers/save", data={"csrf": c.csrf, "title": "x", "details_bn": "x",
                                               "details_en": "x", "product_id": str(p.id)})
    assert r.status_code == 404


def test_login_rate_limit(two_sellers):
    _, a, _ = two_sellers
    c = TestClient(app)
    token = re.search(r'name="csrf" value="([^"]+)"', c.get("/dashboard/login").text).group(1)
    for _ in range(10):
        c.post("/dashboard/login", data={"email": a.email, "password": "bad", "csrf": token})
    r = c.post("/dashboard/login", data={"email": a.email, "password": "pass1234", "csrf": token})
    assert "Too many wrong tries" in r.text


def test_huge_number_rejected(two_sellers):
    _, a, _ = two_sellers
    c = login(a)
    r = c.post("/dashboard/products/save", data={"csrf": c.csrf, "name": "X",
                                                 "price": "99999999999", "stock": "1"})
    assert "whole number" in r.text


def test_deleting_product_deletes_its_offer(two_sellers):
    from app.models import Offer
    db, a, _ = two_sellers
    p = Product(seller_id=a.id, name="Temp", price=1, stock=1)
    db.add(p)
    db.commit()
    o = Offer(seller_id=a.id, product_id=p.id, title="t", details_bn="x", details_en="x")
    db.add(o)
    db.commit()
    oid = o.id
    c = login(a)
    c.post(f"/dashboard/products/{p.id}/delete", data={"csrf": c.csrf})
    db.expire_all()
    assert db.get(Offer, oid) is None  # not turned into a shop-wide offer


def test_test_bot_page(two_sellers):
    db, a, _ = two_sellers
    db.add(Product(seller_id=a.id, name="Test Kurti", category="kurti", price=999, stock=3))
    db.commit()
    from app.indexing import reindex_seller
    reindex_seller(db, a.id)
    c = login(a)
    c.post("/dashboard/test-bot", data={"csrf": c.csrf, "text": "test kurti dam koto"})
    page = c.get("/dashboard/test-bot").text
    assert "999" in page
    # the test chat is not shown as a real customer chat
    assert "dashboard-test" not in c.get("/dashboard/chats/all").text
    c.post("/dashboard/test-bot/reset", data={"csrf": c.csrf})
    assert "999" not in c.get("/dashboard/test-bot").text


def test_unanswered_list(two_sellers):
    db, a, _ = two_sellers
    handle_message(db, a, "cust-" + uuid.uuid4().hex[:6], "weather kemon aj")
    c = login(a)
    page = c.get("/dashboard/unanswered").text
    assert "weather kemon aj" in page
    # one click: a new FAQ form already filled with the customer's words
    assert "/dashboard/faqs/new?q=weather%20kemon%20aj" in page
    form = c.get("/dashboard/faqs/new", params={"q": "weather kemon aj"}).text
    assert 'value="weather kemon aj"' in form and ">weather kemon aj</textarea>" in form


def test_csv_import(two_sellers):
    db, a, _ = two_sellers
    c = login(a)
    csv_text = ("name,category,price,sizes,colors,stock,keywords\n"
                'Mint Kurti,kurti,1100,"M,L",Mint,4,"mint kurti, মিন্ট কুর্তি"\n'
                "Bad Row,kurti,abc,,,1,\n"
                ",kurti,100,,,1,\n"
                "Mint Kurti,kurti,1200,\"M,L\",Mint,4,\n")
    r = c.post("/dashboard/products/import", data={"csrf": c.csrf},
               files={"file": ("p.csv", csv_text.encode("utf-8-sig"), "text/csv")})
    assert "Added: <b>1</b>" in r.text and "Updated: <b>1</b>" in r.text
    assert "Line 3" in r.text and "Line 4" in r.text
    p = db.query(Product).filter_by(seller_id=a.id, name="Mint Kurti").one()
    assert p.price == 1200  # second row updated the first
    reply = handle_message(db, a, "cust-" + uuid.uuid4().hex[:6], "mint kurti dam koto")
    assert "1,200" in reply


def test_csv_import_needs_columns(two_sellers):
    _, a, _ = two_sellers
    c = login(a)
    r = c.post("/dashboard/products/import", data={"csrf": c.csrf},
               files={"file": ("p.csv", b"title,cost\nx,1\n", "text/csv")})
    assert "Missing column" in r.text


def test_csv_template_download(two_sellers):
    _, a, _ = two_sellers
    c = login(a)
    r = c.get("/dashboard/products/import/template.csv")
    assert r.status_code == 200 and r.text.startswith("name,category,price")
