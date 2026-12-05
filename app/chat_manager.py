"""Chat manager (Day 4 + Day 5): decide what the bot says.

Flow for each customer message:
1. Save it. If a human seller has taken over this chat, stay quiet.
2. Detect language (reply in Bangla or English) and tone.
3. Find intents (price, size, delivery, human ...) and the product.
4. Build a short reply with exact facts from the database.
5. "Answer first, offer later": add one offer only after a few answered questions.
6. Not confident? Hand the chat to the seller.
"""
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import matcher, replies
from app.config import settings
from app.models import Conversation, Message, Offer, Product, Seller
from app.nlp.intents import FAQ_TOPICS, content_words, detect_intents, matched_phrases, price_limit
from app.nlp.spelling import fix_spelling
from app.nlp.language import detect_language, detect_tone, is_language_clear, reply_language

TEST_PSID = "dashboard-test"  # the seller's own "Test the bot" chat in the dashboard

PRODUCT_INTENTS = {"price", "size", "color", "stock"}
_SIZE_TOKEN = re.compile(r"\b(xxs|xs|s|m|l|xl|xxl|xxxl|[2-5]xl|free\s?size|3[0-9]|4[0-8])\b", re.I)


def get_conversation(db: Session, seller: Seller, psid: str) -> Conversation:
    """Find this customer's chat with this seller, or start a new one."""
    conv = db.query(Conversation).filter_by(seller_id=seller.id, customer_psid=psid).first()
    if conv is not None:
        return conv
    try:
        # SAVEPOINT: if two messages from a new customer arrive at the same moment,
        # the second insert fails on the unique key; then we read the first one.
        with db.begin_nested():
            conv = Conversation(seller_id=seller.id, customer_psid=psid,
                                status="bot", questions_answered=0, offer_shown=False)
            db.add(conv)
        return conv
    except IntegrityError:
        return db.query(Conversation).filter_by(seller_id=seller.id, customer_psid=psid).one()


def _active_offer(db: Session, seller_id: int, product_id: int | None) -> Offer | None:
    """A product's own offer first, then a shop-wide offer. Skips expired offers."""
    now = datetime.now(timezone.utc)
    q = db.query(Offer).filter(
        Offer.seller_id == seller_id, Offer.is_active.is_(True),
        or_(Offer.ends_at.is_(None), Offer.ends_at > now),
    )
    if product_id:
        own = q.filter(Offer.product_id == product_id).first()
        if own:
            return own
    return q.filter(Offer.product_id.is_(None)).first()


def _size_answer(p: Product, text: str, lang: str) -> str | None:
    """'L size ache?' -> a direct yes/no for that size."""
    m = _SIZE_TOKEN.search(text)
    if not m or not p.sizes:
        return None
    asked = m.group(1).upper().replace(" ", "")
    sizes = [s.strip().upper().replace(" ", "") for s in p.sizes.split(",")]
    if asked in sizes and p.stock > 0:
        return f"হ্যাঁ, {asked} সাইজ আছে ✅" if lang == "bn" else f"Yes, size {asked} is available ✅"
    return f"দুঃখিত, {asked} সাইজ নেই।" if lang == "bn" else f"Sorry, size {asked} is not available."


def _search(db: Session, seller_id: int, text: str) -> list[Product]:
    """Product search by words and/or a price limit ('1000 takar niche')."""
    limit = price_limit(text)
    products = []
    if content_words(text):
        products = [m.item for m in matcher.find_products(db, seller_id, text, limit=10)]
    if not products and (limit or not content_words(text)):
        products = (db.query(Product)
                    .filter(Product.seller_id == seller_id, Product.is_active.is_(True))
                    .order_by(Product.price).limit(10).all())
    if limit:
        products = [p for p in products if p.price <= limit]
    return [p for p in products if p.stock > 0][:5]


@dataclass
class Reply:
    lines: list[str]
    confidence: float | None = None  # match score, saved with the bot message
    handover: bool = False           # True: give the chat to the seller
    counted: bool = False            # True: a real question was answered (for offers)
    small_talk: bool = False         # greeting / thanks / ok


def build_reply(db: Session, seller: Seller, conv: Conversation, text: str, lang: str) -> Reply:
    if settings.spell_fix:
        text = fix_spelling(db, seller.id, text)
    intents = detect_intents(text)
    words = content_words(text)
    limit = price_limit(text)

    if intents & {"human", "order_issue", "business"}:
        return Reply([replies.handover(lang)], 1.0, handover=True)
    if "greeting" in intents and not (intents - {"greeting", "thanks"}) and not words:
        return Reply([replies.greeting(lang, text)], small_talk=True)
    if intents & {"thanks", "ack"} and not (intents - {"thanks", "greeting", "ack"}) and not words:
        line = replies.thanks(lang) if "thanks" in intents else replies.ack(lang)
        return Reply([line], small_talk=True)

    lines: list[str] = []
    confidence: float | None = None
    best = matcher.find_best_product(db, seller.id, text) if words else None

    # 1) Product search: "kurti dekhan", "1000 takar niche ki ache"
    #    (skipped when the customer clearly named one product)
    topic_only = bool(intents & FAQ_TOPICS) and not (intents & PRODUCT_INTENTS)
    if ("search" in intents and best is None and not topic_only) or limit:
        found = _search(db, seller.id, text)
        if found:
            lines += replies.product_list(found, lang)
            confidence = 1.0
            if len(found) == 1:
                conv.last_product_id = found[0].id

    # 2) A question about one product (or a follow-up about the last one)
    #    Skipped for shop-policy questions with no product named ("bkash number din")
    if not lines and (intents & PRODUCT_INTENTS or (words and (best or not topic_only))):
        product = best.item if best else None
        if best:
            confidence = best.score
        if product is None and words:
            options = matcher.find_products(db, seller.id, text, limit=5)
            if len(options) > 1:
                # several close matches: show them and let the customer pick
                return Reply(replies.product_list([m.item for m in options], lang)
                             + [replies.ask_which_product(lang)], options[0].score)
        # follow-up like "ar onno color ache?" (no product named): use the last product
        if product is None and not words and conv.last_product_id and intents & PRODUCT_INTENTS:
            last = db.get(Product, conv.last_product_id)
            if last is not None and last.is_active:  # it may be hidden/deleted since
                product = last
                confidence = 1.0
        if product is not None:
            conv.last_product_id = product.id
            size_line = _size_answer(product, text, lang) if "size" in intents else None
            if size_line:
                lines += [f"🛍️ {product.name}", size_line]
            else:
                lines += replies.product_facts(product, intents, lang)
        elif intents & PRODUCT_INTENTS and not intents & {"delivery", "offer"} and not words:
            return Reply([replies.ask_which_product(lang)])

    # 3) Offers asked directly ("offer ache?") are answered right away
    if "offer" in intents:
        offer = _active_offer(db, seller.id, conv.last_product_id)
        if offer:
            lines.append(replies.offer_line(offer, lang))
            conv.offer_shown = True
            confidence = confidence or 1.0

    # 4) FAQ: delivery, payment, return ... (also when nothing else matched)
    if intents & FAQ_TOPICS or not lines:
        faq = matcher.find_faq(db, seller.id, text, matched_phrases(text, intents & FAQ_TOPICS))
        clear_intent = bool(intents - {"greeting", "ack"})
        bar = settings.faq_threshold_intent if clear_intent else settings.faq_threshold
        if faq and faq.score >= bar:
            lines.append(replies.faq_answer(faq.item, lang))
            confidence = min(confidence or 1.0, faq.score)

    if not lines:
        return Reply([replies.handover(lang)], confidence, handover=True)  # not confident
    return Reply(lines, confidence, counted=True)


def handle_message(db: Session, seller: Seller, psid: str, text: str,
                   test_mode: bool = False) -> str | None:
    """test_mode: the dashboard's "Test the bot" chat; works even when the bot is OFF."""
    conv = get_conversation(db, seller, psid)
    lang_in = detect_language(text)
    if len(text.split()) <= 2 and not is_language_clear(text):
        # Short unclear messages ("ok", "L?", "price?"): keep the chat's language
        prev = (db.query(Message.language)
                .filter_by(conversation_id=conv.id, sender="customer")
                .order_by(Message.id.desc()).first())
        if prev and prev.language:
            lang_in = prev.language
    lang = reply_language(lang_in)
    tone = detect_tone(text)
    db.add(Message(seller_id=seller.id, conversation_id=conv.id, sender="customer",
                   text=text, language=lang_in))

    if conv.status == "human" and _auto_return_due(db, seller, conv):
        conv.status = "bot"  # the seller set "give chats back to the bot after N hours"

    if conv.status == "human" or not (seller.bot_enabled or test_mode):
        conv.updated_at = func.now()  # new message: move the chat to the top for the seller
        db.commit()
        return None  # the seller is replying (or turned the bot off); the bot stays quiet

    r = build_reply(db, seller, conv, text, lang)
    lines = r.lines

    if r.handover:
        conv.status = "human"
    elif r.counted:
        conv.questions_answered += 1
        # 5) Answer first, offer later
        offer_after = seller.offer_after or settings.offer_after
        if conv.questions_answered >= offer_after and not conv.offer_shown:
            offer = _active_offer(db, seller.id, conv.last_product_id)
            if offer:
                lines.append(replies.offer_line(offer, lang))
                conv.offer_shown = True

    first = replies.opener(lang, tone)
    if first and r.counted:
        lines = [first] + lines
    reply = replies.join(lines)
    db.add(Message(seller_id=seller.id, conversation_id=conv.id, sender="bot",
                   text=reply, language=lang, confidence=r.confidence, needs_human=r.handover))
    conv.updated_at = func.now()  # so the dashboard shows recent chats first
    db.commit()
    return reply


def _auto_return_due(db: Session, seller: Seller, conv: Conversation) -> bool:
    """True if the seller's auto-return time has passed since the last seller/bot message."""
    if not seller.auto_return_hours:
        return False
    last = (db.query(func.max(Message.created_at))
            .filter(Message.conversation_id == conv.id, Message.sender.in_(("seller", "bot")))
            .scalar())
    return last is not None and \
        datetime.now(timezone.utc) - last > timedelta(hours=seller.auto_return_hours)


def _last_language(db: Session, conv: Conversation) -> str:
    prev = (db.query(Message.language)
            .filter_by(conversation_id=conv.id, sender="customer")
            .filter(Message.language.is_not(None))
            .order_by(Message.id.desc()).first())
    return reply_language(prev.language) if prev else "bn"


def handle_attachment(db: Session, seller: Seller, psid: str, kinds: str) -> str | None:
    """Customer sent a photo/voice/file. The bot can't read it yet, so the seller takes over."""
    conv = get_conversation(db, seller, psid)
    lang = _last_language(db, conv)
    db.add(Message(seller_id=seller.id, conversation_id=conv.id, sender="customer",
                   text=f"[{kinds}]"))
    conv.updated_at = func.now()
    if conv.status == "human":
        db.commit()
        return None
    conv.status = "human"
    reply = replies.handover(lang)
    db.add(Message(seller_id=seller.id, conversation_id=conv.id, sender="bot", text=reply,
                   language=lang, needs_human=True))
    db.commit()
    return reply


def handle_seller_message(db: Session, seller: Seller, psid: str, text: str) -> None:
    """The seller replied from the Facebook Page inbox: save it, and the bot steps back."""
    conv = get_conversation(db, seller, psid)
    db.add(Message(seller_id=seller.id, conversation_id=conv.id, sender="seller", text=text))
    conv.status = "human"
    conv.updated_at = func.now()
    db.commit()
