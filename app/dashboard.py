"""Seller dashboard (Day 6): login, products, FAQs, offers, handover chats.

Every query is filtered by the logged-in seller's id (multi-tenant rule).
"""
import csv
import io
import secrets
from pathlib import Path

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
import redis
from sqlalchemy import func
from sqlalchemy.orm import Session

from app import messenger_api
from app.config import settings
from app.config import settings as app_settings
from app.db import get_db
from app.indexing import index_faq, index_product
from app.chat_manager import TEST_PSID, handle_message, suggestions
from app.models import FAQ, Conversation, Message, Offer, Product, Seller
from app.security import hash_password, verify_password

router = APIRouter(prefix="/dashboard")
_redis = redis.Redis.from_url(settings.redis_url, socket_timeout=2)
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")


# ---------- form fields for each editable table ----------
# (field name, label, input type, required)
FIELDS = {
    "products": [
        ("name", "Name", "text", True),
        ("category", "Category (e.g. kurti, saree)", "text", False),
        ("price", "Price (Taka)", "number", True),
        ("sizes", "Sizes, comma separated (S,M,L)", "text", False),
        ("colors", "Colors, comma separated (Red,Blue)", "text", False),
        ("stock", "Stock (pieces)", "number", True),
        ("keywords", "Other names customers use (lal kurti, লাল কুর্তি)", "text", False),
        ("description", "Description", "textarea", False),
        ("is_active", "Show to customers", "checkbox", False),
    ],
    "faqs": [
        ("question", "Question", "text", True),
        ("keywords", "Other ways customers ask (delivery charge koto, ডেলিভারি চার্জ)", "textarea", False),
        ("answer_bn", "Answer in Bangla", "textarea", True),
        ("answer_en", "Answer in English", "textarea", True),
    ],
    "offers": [
        ("title", "Title", "text", True),
        ("details_bn", "Offer in Bangla", "textarea", True),
        ("details_en", "Offer in English", "textarea", True),
        ("product_id", "Only for product (empty = whole shop)", "product", False),
        ("is_active", "Active", "checkbox", False),
    ],
}
MODELS = {"products": Product, "faqs": FAQ, "offers": Offer}
TITLES = {"products": "Products", "faqs": "FAQs", "offers": "Offers"}


# ---------- login helpers ----------

class NotLoggedIn(Exception):
    pass


def current_seller(request: Request, db: Session = Depends(get_db)) -> Seller:
    seller_id = request.session.get("seller_id")
    seller = db.get(Seller, seller_id) if seller_id else None
    if seller is None or not seller.is_active:
        raise NotLoggedIn()
    return seller


def csrf_token(request: Request) -> str:
    """One random token per login session; every POST form must send it back."""
    if "csrf" not in request.session:
        request.session["csrf"] = secrets.token_urlsafe(32)
    return request.session["csrf"]


def check_csrf(request: Request, token: str) -> None:
    expected = request.session.get("csrf")
    if not expected or not secrets.compare_digest(token or "", expected):
        raise HTTPException(status_code=403, detail="Form expired. Go back and try again.")


def render(request: Request, name: str, **ctx) -> HTMLResponse:
    ctx.setdefault("seller", None)
    return templates.TemplateResponse(request, name, {"csrf": csrf_token(request), **ctx})


def owned(db: Session, model, item_id: int, seller: Seller):
    """Get a row only if it belongs to this seller, else 404."""
    item = db.get(model, item_id)
    if item is None or item.seller_id != seller.id:
        raise HTTPException(status_code=404)
    return item


# ---------- login / logout ----------

@router.get("/login")
def login_page(request: Request):
    return render(request, "login.html", error=None)


_DUMMY_HASH = hash_password(secrets.token_hex(16))
_MAX_FAILS = 10          # wrong passwords allowed ...
_FAIL_WINDOW = 15 * 60   # ... per email in 15 minutes


def _too_many_fails(email: str) -> bool:
    try:
        return int(_redis.get(f"loginfail:{email}") or 0) >= _MAX_FAILS
    except redis.RedisError:
        return False


def _record_fail(email: str) -> None:
    try:
        key = f"loginfail:{email}"
        if _redis.incr(key) == 1:
            _redis.expire(key, _FAIL_WINDOW)
    except redis.RedisError:
        pass


@router.post("/login")
def login(request: Request, email: str = Form(...), password: str = Form(...),
          csrf: str = Form(""), db: Session = Depends(get_db)):
    check_csrf(request, csrf)
    email = email.strip().lower()
    if _too_many_fails(email):
        return render(request, "login.html",
                      error="Too many wrong tries. Please wait 15 minutes.")
    seller = db.query(Seller).filter(func.lower(Seller.email) == email).first()
    # Always check a hash (a dummy one if the email is unknown) so the answer time
    # does not tell an attacker which emails exist.
    stored = seller.password_hash if seller else _DUMMY_HASH
    if not verify_password(password, stored) or seller is None:
        _record_fail(email)
        return render(request, "login.html", error="Wrong email or password.")
    request.session.clear()
    request.session["seller_id"] = seller.id
    return RedirectResponse("/dashboard", status_code=303)


@router.post("/logout")
def logout(request: Request, csrf: str = Form("")):
    check_csrf(request, csrf)
    request.session.clear()
    return RedirectResponse("/dashboard/login", status_code=303)


# ---------- home ----------

@router.get("")
def home(request: Request, seller: Seller = Depends(current_seller), db: Session = Depends(get_db)):
    sid = seller.id
    counts = {
        "products": db.query(Product).filter_by(seller_id=sid).count(),
        "faqs": db.query(FAQ).filter_by(seller_id=sid).count(),
        "offers": db.query(Offer).filter_by(seller_id=sid, is_active=True).count(),
        "chats": db.query(Conversation).filter_by(seller_id=sid)
                   .filter(Conversation.customer_psid != TEST_PSID).count(),
        "handover": db.query(Conversation).filter_by(seller_id=sid, status="human")
                      .filter(Conversation.customer_psid != TEST_PSID).count(),
    }
    return render(request, "home.html", seller=seller, counts=counts)


# ---------- settings ----------

@router.get("/settings")
def settings_page(request: Request, seller: Seller = Depends(current_seller)):
    return render(request, "settings.html", seller=seller, saved=False, error=None,
                  default_offer=app_settings.offer_after)


@router.post("/settings")
def settings_save(request: Request, csrf: str = Form(""), name: str = Form(...),
                  bot_enabled: str = Form(""), offer_after: str = Form(""),
                  auto_return_hours: str = Form("0"),
                  seller: Seller = Depends(current_seller), db: Session = Depends(get_db)):
    check_csrf(request, csrf)
    error = None
    offer_after, auto_return_hours = offer_after.strip(), auto_return_hours.strip() or "0"
    if not name.strip():
        error = "Shop name is required."
    elif offer_after and not (offer_after.isdigit() and 1 <= int(offer_after) <= 20):
        error = "Offer after: a number from 1 to 20 (or empty for the default)."
    elif not (auto_return_hours.isdigit() and 0 <= int(auto_return_hours) <= 168):
        error = "Give back to bot: a number of hours from 0 to 168."
    if error is None:
        seller.name = name.strip()[:200]
        seller.bot_enabled = bot_enabled == "on"
        seller.offer_after = int(offer_after) if offer_after else None
        seller.auto_return_hours = int(auto_return_hours)
        db.commit()
    return render(request, "settings.html", seller=seller, saved=error is None, error=error,
                  default_offer=app_settings.offer_after)


# ---------- test the bot (no Facebook needed) ----------

def _test_conv(db: Session, seller: Seller) -> Conversation | None:
    return db.query(Conversation).filter_by(seller_id=seller.id, customer_psid=TEST_PSID).first()


@router.get("/test-bot")
def test_bot(request: Request, seller: Seller = Depends(current_seller), db: Session = Depends(get_db)):
    conv = _test_conv(db, seller)
    msgs = (db.query(Message).filter_by(seller_id=seller.id, conversation_id=conv.id)
            .order_by(Message.id).all()) if conv else []
    chips = suggestions(db, seller, TEST_PSID) if msgs else []
    return render(request, "test_bot.html", seller=seller, messages=msgs, chips=chips)


@router.post("/test-bot")
def test_bot_send(request: Request, text: str = Form(...), csrf: str = Form(""),
                  seller: Seller = Depends(current_seller), db: Session = Depends(get_db)):
    check_csrf(request, csrf)
    conv = _test_conv(db, seller)
    if conv and conv.status == "human":
        conv.status = "bot"  # in the test chat, keep the bot talking after a handover
    if text.strip():
        handle_message(db, seller, TEST_PSID, text.strip()[:1000], test_mode=True)
    return RedirectResponse("/dashboard/test-bot", status_code=303)


@router.post("/test-bot/reset")
def test_bot_reset(request: Request, csrf: str = Form(""),
                   seller: Seller = Depends(current_seller), db: Session = Depends(get_db)):
    check_csrf(request, csrf)
    conv = _test_conv(db, seller)
    if conv:
        db.delete(conv)
        db.commit()
    return RedirectResponse("/dashboard/test-bot", status_code=303)


# ---------- questions the bot could not answer ----------

@router.get("/unanswered")
def unanswered(request: Request, seller: Seller = Depends(current_seller), db: Session = Depends(get_db)):
    """Customer messages that ended in a handover: ideas for new FAQs or keywords."""
    test = _test_conv(db, seller)
    bot_msgs = (db.query(Message).filter_by(seller_id=seller.id, sender="bot", needs_human=True)
                .filter(Message.conversation_id != (test.id if test else -1))
                .order_by(Message.id.desc()).limit(50).all())
    rows = []
    for bm in bot_msgs:
        question = (db.query(Message)
                    .filter(Message.conversation_id == bm.conversation_id,
                            Message.sender == "customer", Message.id < bm.id)
                    .order_by(Message.id.desc()).first())
        if question:
            rows.append((question, bm))
    return render(request, "unanswered.html", seller=seller, rows=rows)


# ---------- import products from a CSV file (Excel / Google Sheets "Save as CSV") ----------

CSV_COLUMNS = ["name", "category", "price", "sizes", "colors", "stock", "keywords", "description"]
_MAX_CSV_BYTES = 1_000_000
_MAX_CSV_ROWS = 2000


@router.get("/products/import")
def import_page(request: Request, seller: Seller = Depends(current_seller)):
    return render(request, "import.html", seller=seller, result=None, columns=CSV_COLUMNS)


@router.get("/products/import/template.csv")
def import_template(seller: Seller = Depends(current_seller)):
    body = ",".join(CSV_COLUMNS) + "\n" + \
        'Red Cotton Kurti,kurti,1250,"S,M,L,XL","Red,Maroon",12,"lal kurti, লাল কুর্তি",Soft cotton\n'
    return Response(body, media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=products-template.csv"})


def parse_products_csv(raw: bytes) -> tuple[list[dict], list[str]]:
    """Check every row. Returns (good rows, error messages with line numbers)."""
    try:
        text = raw.decode("utf-8-sig")  # utf-8-sig: also reads Excel's UTF-8 files
    except UnicodeDecodeError:
        return [], ["The file is not UTF-8. In Excel use 'CSV UTF-8' when saving."]
    reader = csv.DictReader(io.StringIO(text))
    header = [h.strip().lower() for h in (reader.fieldnames or [])]
    missing = {"name", "price"} - set(header)
    if missing:
        return [], [f"Missing column(s): {', '.join(sorted(missing))}. First row must be: {','.join(CSV_COLUMNS)}"]
    reader.fieldnames = header
    rows, errors = [], []
    for line, rec in enumerate(reader, start=2):  # line 1 is the header
        if line - 1 > _MAX_CSV_ROWS:
            errors.append(f"Only the first {_MAX_CSV_ROWS} products were read.")
            break
        rec = {k: (v or "").strip() for k, v in rec.items() if k in CSV_COLUMNS}
        if not any(rec.values()):
            continue  # empty line
        if not rec.get("name"):
            errors.append(f"Line {line}: name is empty")
            continue
        bad = [c for c in ("price", "stock") if rec.get(c) and (not rec[c].isdigit() or len(rec[c]) > 9)]
        if bad or not rec.get("price"):
            errors.append(f"Line {line} ({rec['name']}): price/stock must be whole numbers")
            continue
        rec["price"] = int(rec["price"])
        rec["stock"] = int(rec["stock"]) if rec.get("stock") else 0
        rows.append(rec)
    return rows, errors


@router.post("/products/import")
async def import_products(request: Request, seller: Seller = Depends(current_seller),
                          db: Session = Depends(get_db)):
    form = await request.form()
    check_csrf(request, form.get("csrf"))
    upload = form.get("file")
    raw = await upload.read(_MAX_CSV_BYTES + 1) if upload and hasattr(upload, "read") else b""
    if not raw:
        result = {"added": 0, "updated": 0, "errors": ["Please choose a CSV file."]}
    elif len(raw) > _MAX_CSV_BYTES:
        result = {"added": 0, "updated": 0, "errors": ["File is too big (max 1 MB)."]}
    else:
        rows, errors = parse_products_csv(raw)
        added = updated = 0
        existing = {p.name.strip().lower(): p for p in db.query(Product).filter_by(seller_id=seller.id)}
        for rec in rows:
            p = existing.get(rec["name"].lower())
            if p is None:
                p = Product(seller_id=seller.id, is_active=True)
                db.add(p)
                existing[rec["name"].lower()] = p
                added += 1
            else:
                updated += 1
            for k, v in rec.items():
                setattr(p, k, v if v != "" else None)
            index_product(p)
        db.commit()
        result = {"added": added, "updated": updated, "errors": errors}
    return render(request, "import.html", seller=seller, result=result, columns=CSV_COLUMNS)


# ---------- products / FAQs / offers (same code for all three) ----------

def _check_kind(kind: str) -> None:
    if kind not in MODELS:
        raise HTTPException(status_code=404)


def _form_values(kind: str, form) -> tuple[dict, str | None]:
    """Read and check the form. Returns (values, error message)."""
    values = {}
    for name, label, ftype, required in FIELDS[kind]:
        raw = (form.get(name) or "").strip()
        if ftype == "checkbox":
            values[name] = raw == "on"
            continue
        if required and not raw:
            return values, f"{label} is required."
        if ftype in ("number", "product"):
            if raw and (not raw.isdigit() or len(raw) > 9):
                return values, f"{label} must be a whole number (0 to 999,999,999)."
            values[name] = int(raw) if raw else (0 if ftype == "number" else None)
        else:
            values[name] = raw or None
    return values, None


def _products(db: Session, seller: Seller):
    return db.query(Product).filter_by(seller_id=seller.id).order_by(Product.name).all()


@router.get("/{kind}")
def list_items(kind: str, request: Request, seller: Seller = Depends(current_seller),
               db: Session = Depends(get_db)):
    _check_kind(kind)
    model = MODELS[kind]
    items = db.query(model).filter_by(seller_id=seller.id).order_by(model.id).all()
    return render(request, "list.html", seller=seller, kind=kind, title=TITLES[kind], items=items)


@router.get("/{kind}/new")
def new_item(kind: str, request: Request, q: str = "", seller: Seller = Depends(current_seller),
             db: Session = Depends(get_db)):
    _check_kind(kind)
    values = {"is_active": True}
    if kind == "faqs" and q:
        # from "Unanswered": the customer's own words become the question and a keyword,
        # so the bot matches this wording next time
        values.update(question=q[:300], keywords=q[:300])
    return render(request, "form.html", seller=seller, kind=kind, title=TITLES[kind],
                  fields=FIELDS[kind], values=values, item_id=None,
                  products=_products(db, seller), error=None)


@router.get("/{kind}/{item_id}/edit")
def edit_item(kind: str, item_id: int, request: Request,
              seller: Seller = Depends(current_seller), db: Session = Depends(get_db)):
    _check_kind(kind)
    item = owned(db, MODELS[kind], item_id, seller)
    values = {name: getattr(item, name) for name, *_ in FIELDS[kind]}
    return render(request, "form.html", seller=seller, kind=kind, title=TITLES[kind],
                  fields=FIELDS[kind], values=values, item_id=item_id,
                  products=_products(db, seller), error=None)


@router.post("/{kind}/save")
async def save_item(kind: str, request: Request, seller: Seller = Depends(current_seller),
                    db: Session = Depends(get_db)):
    _check_kind(kind)
    form = await request.form()
    check_csrf(request, form.get("csrf"))
    values, error = _form_values(kind, form)
    item_id = form.get("item_id")

    if not error and values.get("product_id"):
        owned(db, Product, values["product_id"], seller)  # can't link another seller's product
    if error:
        return render(request, "form.html", seller=seller, kind=kind, title=TITLES[kind],
                      fields=FIELDS[kind], values=values, item_id=item_id,
                      products=_products(db, seller), error=error)

    model = MODELS[kind]
    item = owned(db, model, int(item_id), seller) if item_id else model(seller_id=seller.id)
    for k, v in values.items():
        setattr(item, k, v)
    # New or changed text: make its embedding now, so the bot can answer at once
    if kind == "products":
        index_product(item)
    elif kind == "faqs":
        index_faq(item)
    db.add(item)
    db.commit()
    return RedirectResponse(f"/dashboard/{kind}", status_code=303)


@router.post("/{kind}/{item_id}/delete")
def delete_item(kind: str, item_id: int, request: Request, csrf: str = Form(""),
                seller: Seller = Depends(current_seller), db: Session = Depends(get_db)):
    _check_kind(kind)
    check_csrf(request, csrf)
    db.delete(owned(db, MODELS[kind], item_id, seller))
    db.commit()
    return RedirectResponse(f"/dashboard/{kind}", status_code=303)


# ---------- chats and handover ----------

@router.get("/chats/all")
def chats(request: Request, seller: Seller = Depends(current_seller), db: Session = Depends(get_db)):
    rows = (db.query(Conversation).filter_by(seller_id=seller.id)
            .filter(Conversation.customer_psid != TEST_PSID)
            .order_by(Conversation.status.desc(), Conversation.updated_at.desc()).limit(100).all())
    return render(request, "chats.html", seller=seller, chats=rows)


@router.get("/chats/{conv_id}")
def chat_view(conv_id: int, request: Request, seller: Seller = Depends(current_seller),
              db: Session = Depends(get_db)):
    conv = owned(db, Conversation, conv_id, seller)
    msgs = (db.query(Message).filter_by(seller_id=seller.id, conversation_id=conv.id)
            .order_by(Message.id).all())
    return render(request, "chat.html", seller=seller, conv=conv, messages=msgs, error=None)


@router.post("/chats/{conv_id}/reply")
def chat_reply(conv_id: int, request: Request, text: str = Form(...), csrf: str = Form(""),
               seller: Seller = Depends(current_seller), db: Session = Depends(get_db)):
    check_csrf(request, csrf)
    conv = owned(db, Conversation, conv_id, seller)
    text = text.strip()
    if text:
        sent = bool(seller.page_access_token) and messenger_api.send_text(
            seller.page_access_token, conv.customer_psid, text)
        db.add(Message(seller_id=seller.id, conversation_id=conv.id, sender="seller",
                       text=text if sent else f"[NOT SENT] {text}"))
        conv.status = "human"  # the seller is talking now
        db.commit()
    return RedirectResponse(f"/dashboard/chats/{conv.id}", status_code=303)


@router.post("/chats/{conv_id}/status")
def chat_status(conv_id: int, request: Request, status: str = Form(...), csrf: str = Form(""),
                seller: Seller = Depends(current_seller), db: Session = Depends(get_db)):
    """Give the chat back to the bot ("bot") or take it over ("human")."""
    check_csrf(request, csrf)
    if status not in ("bot", "human"):
        raise HTTPException(status_code=400)
    conv = owned(db, Conversation, conv_id, seller)
    conv.status = status
    db.commit()
    return RedirectResponse(f"/dashboard/chats/{conv.id}", status_code=303)
