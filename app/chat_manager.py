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
from app.nlp.intents import (FAQ_TOPICS, color_words, content_words, detect_intents,
                             matched_phrases, picked_number, price_limit)
from app.nlp.spelling import fix_spelling
from app.nlp.language import detect_language, detect_tone, is_language_clear, reply_language

TEST_PSID = "dashboard-test"  # the seller's own "Test the bot" chat in the dashboard

PRODUCT_INTENTS = {"price", "size", "color", "stock"}
_SIZE_TOKEN = re.compile(r"\b(xxs|xs|s|m|l|xl|xxl|xxxl|[2-5]xl|free\s?size|3[0-9]|4[0-8]|5[0-8])\b", re.I)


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


def _offers(db: Session, seller_id: int, product_id: int | None) -> list[Offer]:
    """All active offers: this product's own offer first, then shop-wide, then the rest.
    Skips expired offers."""
    now = datetime.now(timezone.utc)
    offers = (db.query(Offer)
              .filter(Offer.seller_id == seller_id, Offer.is_active.is_(True),
                      or_(Offer.ends_at.is_(None), Offer.ends_at > now))
              .order_by(Offer.id).all())
    rank = {product_id: 0, None: 1} if product_id else {None: 0}
    return sorted(offers, key=lambda o: rank.get(o.product_id, 2))


def _ids(csv: str | None) -> list[int]:
    return [int(x) for x in (csv or "").split(",") if x.strip().isdigit()]


def _mark_offers_shown(conv: Conversation, offers: list[Offer]) -> None:
    shown = _ids(conv.shown_offer_ids)
    shown += [o.id for o in offers if o.id not in shown]
    conv.shown_offer_ids = ",".join(map(str, shown))[-200:].lstrip(",")
    conv.offer_shown = True


def _active_offer(db: Session, seller_id: int, product_id: int | None,
                  conv: Conversation | None = None) -> Offer | None:
    """The best offer to mention on its own (one the customer hasn't seen yet)."""
    shown = _ids(conv.shown_offer_ids) if conv else []
    return next((o for o in _offers(db, seller_id, product_id) if o.id not in shown), None)


def _offer_reply(db: Session, seller: Seller, conv: Conversation, lang: str) -> list[str]:
    """Offers asked ("offer ache?", "another offer?"): new ones, or say that's all."""
    offers = _offers(db, seller.id, conv.last_product_id)
    if not offers:
        return []
    shown = _ids(conv.shown_offer_ids)
    new = [o for o in offers if o.id not in shown][:3]
    conv.last_topic = "offer"
    if not new:
        return [replies.no_more_offers(len(offers), lang)]
    _mark_offers_shown(conv, new)
    return replies.offers_answer(new, lang)


def _more_products(db: Session, seller_id: int, conv: Conversation, lang: str) -> list[str]:
    """'ar dekhan' after a list: more products of the same kind that weren't shown."""
    shown = _ids(conv.last_list_ids)
    first = db.get(Product, shown[0]) if shown else None
    q = db.query(Product).filter(Product.seller_id == seller_id, Product.is_active.is_(True),
                                 Product.stock > 0)
    if shown:
        q = q.filter(Product.id.not_in(shown))
    if first is not None and first.category:
        q = q.filter(Product.category == first.category)
    more = q.order_by(Product.price).limit(5).all()
    if not more:
        return [replies.no_more_products(lang)]
    conv.last_list_ids = ",".join(map(str, shown + [p.id for p in more]))[-200:].lstrip(",")
    return replies.product_list(more, lang)


def _size_answer(p: Product, text: str, lang: str) -> list[str] | None:
    """'L size ache?' -> a direct yes/no for that size."""
    m = _SIZE_TOKEN.search(text)
    if not m or not p.sizes:
        return None
    asked = m.group(1).upper().replace(" ", "")
    sizes = [s.strip().upper().replace(" ", "") for s in p.sizes.split(",")]
    return replies.size_answer(p, asked, asked in sizes and p.stock > 0, lang)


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
    follow_up: str | None = None     # a friendly last question ("Which size do you need?")


def _facts(conv: Conversation, product: Product, intents: set[str], lang: str) -> tuple[list[str], str]:
    """Product facts + the follow-up question, kept apart so offers can go in between."""
    lines = replies.product_facts(product, intents, lang, turn=conv.questions_answered or 0)
    return lines[:-1], lines[-1]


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
    if intents & {"thanks", "ack"} and not (intents - {"thanks", "greeting", "ack", "more"}) and not words:
        line = replies.thanks(lang) if "thanks" in intents else replies.ack(lang)
        return Reply([line], small_talk=True)

    # "2 number ta" / "প্রথমটা": the customer picked from the list we just showed
    n = picked_number(text)
    ids = _ids(conv.last_list_ids)
    pick_words = {"number", "no", "nong", "nombor", "nambar", "নম্বর", "নং", "one"}
    if n and ids and not set(words) - pick_words and n <= len(ids):
        # the list stays "open" until the customer names another product, so
        # "2" still works after a question about offers or delivery
        product = db.get(Product, ids[n - 1])
        if product is not None and product.is_active:
            conv.last_product_id, conv.last_topic = product.id, "product"
            facts, question = _facts(conv, product, intents, lang)
            return Reply(facts, 1.0, counted=True, follow_up=question)

    # Short follow-ups with nothing new in them: "ar?", "aro ache?", "more", "another one"
    if "more" in intents and not words and not (intents - {"more", "stock", "search", "ack"}):
        topic = conv.last_topic
        if topic == "offer":
            lines = _offer_reply(db, seller, conv, lang)
            if lines:
                return Reply(lines, 1.0, counted=True)
        if topic == "list":
            return Reply(_more_products(db, seller.id, conv, lang), 1.0, counted=True)
        last = db.get(Product, conv.last_product_id) if conv.last_product_id else None
        if topic == "product" and last is not None and last.is_active:
            facts, question = _facts(conv, last, {"price", "size", "color", "stock"}, lang)
            return Reply(facts, 1.0, counted=True, follow_up=question)
        return Reply([replies.ask_what_more(lang)], small_talk=True)

    # A follow-up about the last product's size or color, with no product named:
    # "58 hobe?", "what about S?", "kalo ta ache?", "সাদা আছে?"
    last = db.get(Product, conv.last_product_id) if conv.last_product_id else None
    others = intents - {"stock", "size", "color", "more", "ack"}
    if last is not None and last.is_active and not others and not limit:
        colors = color_words(text)
        rest = [w for w in words if not color_words(w)]
        if colors and not rest:
            have = [c.strip().lower() for c in (last.colors or "").split(",")]
            ok = colors[0] in have and last.stock > 0
            conv.last_topic = "product"
            lines = replies.color_answer(last, colors[0].title(), ok, lang)
            return Reply(lines[:-1], 1.0, counted=True, follow_up=lines[-1])
        size_lines = _size_answer(last, text, lang) if not words else None
        if size_lines:
            conv.last_topic = "product"
            return Reply(size_lines[:-1], 1.0, counted=True, follow_up=size_lines[-1])

    lines: list[str] = []
    confidence: float | None = None
    follow_up: str | None = None
    best = matcher.find_best_product(db, seller.id, text) if words else None

    # 1) Product search: "kurti dekhan", "1000 takar niche ki ache"
    #    (skipped when the customer clearly named one product)
    if intents & FAQ_TOPICS and intents & PRODUCT_INTENTS == {"stock"}:
        # "hijab er real pic ache?": the "ache" is part of a policy question, not "in stock?"
        intents = intents - {"stock"}
    topic_only = bool(intents & FAQ_TOPICS) and not (intents & PRODUCT_INTENTS)
    # "size ki ki ache?" right after a product: a question about that product, not a search
    about_last = bool(intents & PRODUCT_INTENTS) and not words and conv.last_product_id
    if ("search" in intents and best is None and not topic_only and not about_last) or limit:
        found = _search(db, seller.id, text)
        if found:
            lines += replies.product_list(found, lang)
            confidence = 1.0
            conv.last_topic = "list"
            conv.last_list_ids = ",".join(str(p.id) for p in found)
            if len(found) == 1:
                conv.last_product_id = found[0].id

    # 2) A question about one product (or a follow-up about the last one)
    #    Skipped for shop-policy questions with no product named ("bkash number din")
    if topic_only and best is not None:
        conv.last_product_id = best.item.id  # remember it for the next question
    if not lines and (intents & PRODUCT_INTENTS or (words and not topic_only)):
        product = best.item if best else None
        if best:
            confidence = best.score
        if product is None and words:
            options = matcher.find_products(db, seller.id, text, limit=5)
            if len(options) > 1:
                # several close matches: show them and let the customer pick
                conv.last_topic = "list"
                conv.last_list_ids = ",".join(str(m.item.id) for m in options)
                return Reply(replies.product_list([m.item for m in options], lang, ask=False)
                             + [replies.ask_which_product(lang)], options[0].score)
        # follow-up like "ar onno color ache?" (no product named): use the last product
        if product is None and not words and conv.last_product_id and intents & PRODUCT_INTENTS:
            last = db.get(Product, conv.last_product_id)
            if last is not None and last.is_active:  # it may be hidden/deleted since
                product = last
                confidence = 1.0
        if product is not None:
            if product.id not in _ids(conv.last_list_ids):
                conv.last_list_ids = None  # a new product was named: the old list is closed
            conv.last_product_id = product.id
            conv.last_topic = "product"
            size_lines = _size_answer(product, text, lang) if "size" in intents else None
            if size_lines:
                lines, follow_up = lines + size_lines[:-1], size_lines[-1]
            else:
                facts, follow_up = _facts(conv, product, intents, lang)
                lines += facts
        elif intents & PRODUCT_INTENTS and not intents & {"delivery", "offer"} and not words:
            if intents & PRODUCT_INTENTS == {"size"}:
                # "মাপ জানাবেন" with no product: the size chart answers it
                faq = matcher.find_faq(db, seller.id, text, matched_phrases(text, {"size"}) + ["chart"])
                if faq and faq.score >= settings.faq_threshold_intent and "chart" in \
                        f"{faq.item.question} {faq.item.keywords}".lower():
                    return Reply([replies.faq_answer(faq.item, lang)], faq.score, counted=True)
            return Reply([replies.ask_which_product(lang)])

    # 3) Offers asked directly ("offer ache?") are answered right away
    if "offer" in intents:
        offer_lines = _offer_reply(db, seller, conv, lang)
        if offer_lines:
            lines += offer_lines
            confidence = confidence or 1.0

    # 4) FAQ: delivery, payment, return ... (also when nothing else matched)
    if intents & FAQ_TOPICS or not lines:
        faq = matcher.find_faq(db, seller.id, text, matched_phrases(text, intents & FAQ_TOPICS))
        clear_intent = bool(intents - {"greeting", "ack", "more"})
        bar = settings.faq_threshold_intent if clear_intent else settings.faq_threshold
        if faq and (faq.score >= bar or (faq.sure and faq.score >= settings.faq_threshold_sure)):
            lines.append(replies.faq_answer(faq.item, lang))
            confidence = min(confidence or 1.0, faq.score)
            if conv.last_topic != "offer" or "offer" not in intents:
                conv.last_topic = "faq"

    if not lines:
        return Reply([replies.handover(lang)], confidence, handover=True)  # not confident
    return Reply(lines, confidence, counted=True, follow_up=follow_up)


def handle_message(db: Session, seller: Seller, psid: str, text: str,
                   test_mode: bool = False) -> str | None:
    """test_mode: the dashboard's "Test the bot" chat; works even when the bot is OFF."""
    conv = get_conversation(db, seller, psid)
    lang_in = detect_language(text)
    if len(text.split()) <= 2 and (not is_language_clear(text) or _is_chat_filler(text)):
        # Short unclear messages ("ok", "L?", "price?") and fillers ("ar?", "thanks"):
        # keep the chat's language, so the bot doesn't switch language mid-chat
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
            offer = _active_offer(db, seller.id, conv.last_product_id, conv)
            if offer:
                lines.append(replies.offer_line(offer, lang))
                _mark_offers_shown(conv, [offer])

    first = replies.opener(lang, tone)
    if first and r.counted:
        lines = [first] + lines
    if r.follow_up:
        lines = lines + [r.follow_up]
    reply = replies.join(lines)
    db.add(Message(seller_id=seller.id, conversation_id=conv.id, sender="bot",
                   text=reply, language=lang, confidence=r.confidence, needs_human=r.handover))
    conv.updated_at = func.now()  # so the dashboard shows recent chats first
    db.commit()
    return reply


def suggestions(db: Session, seller: Seller, psid: str) -> list[str]:
    """Buttons to show under the bot's last reply (empty when a human has the chat)."""
    conv = db.query(Conversation).filter_by(seller_id=seller.id, customer_psid=psid).first()
    if conv is None or conv.status != "bot":
        return []
    last = (db.query(Message).filter_by(conversation_id=conv.id, sender="bot")
            .order_by(Message.id.desc()).first())
    if last is None:
        return []
    topic = conv.last_topic
    if conv.questions_answered == 0:
        topic = "start"  # a greeting: help the customer start
    return replies.quick_replies(topic if topic in ("product", "start") else None,
                                 last.language or "bn")


def _is_chat_filler(text: str) -> bool:
    """'ar?', 'more', 'thanks', 'ok': no new words, so they don't change the chat's language.
    Bangla script is always a clear sign, so it still switches."""
    if any("\u0980" <= ch <= "\u09ff" for ch in text):
        return False
    return not content_words(text) and detect_intents(text) <= {"more", "thanks", "ack", "greeting"}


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
