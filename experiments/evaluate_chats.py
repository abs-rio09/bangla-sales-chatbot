"""Score whole chats (set 6+): the right answer AND the right language, turn by turn.

Run:  python -m experiments.evaluate_chats            (set 6)
      python -m experiments.evaluate_chats --set7
"""
import re
import sys
import uuid

from app import models  # noqa: F401
from app.chat_manager import get_conversation, handle_message
from app.db import SessionLocal
from app.models import FAQ, Product, Seller
from experiments.evaluate import outcome

_BN = re.compile(r"[ঀ-৿]")
OFFER_MARKS = ("🎁", "অফারই চলছে", "only offer", "these 2 offers", "just these")
ASK_MARKS = ("আর কী জানতে চান", "What else would you like")


def chat_outcome(reply: str, products: dict, faqs: dict) -> str:
    if any(m in reply for m in ASK_MARKS):
        return "ask"
    got = outcome(reply, products, faqs)
    if got in ("other", "small") and any(m in reply for m in OFFER_MARKS):
        return "offers"
    if reply.lstrip().startswith("🎁") or reply.split("\n", 1)[0].endswith("😊") and "🎁" in reply \
            and not got.startswith(("product:", "faq:")):
        return "offers"
    return got


def run(chats, verbose=True) -> dict:
    with SessionLocal() as db:
        seller = db.query(Seller).filter_by(email="demo@shop.local").one()
        products = {p.name: p for p in db.query(Product).filter_by(seller_id=seller.id)}
        faqs = {f.question: (f.answer_bn, f.answer_en) for f in db.query(FAQ).filter_by(seller_id=seller.id)}
        n = ok = wrong = missed = bad_lang = 0
        for i, turns in enumerate(chats, 1):
            psid = "evalchat-" + uuid.uuid4().hex[:8]
            for text, expected, lang in turns:
                conv = get_conversation(db, seller, psid)
                conv.status = "bot"  # like "Test the bot": keep going after a handover
                db.commit()
                reply = handle_message(db, seller, psid, text) or ""
                got = chat_outcome(reply, products, faqs)
                got_lang = "bn" if _BN.search(reply) else "en"
                n += 1
                good = got == expected
                if not good:
                    if got.startswith(("product:", "faq:")) or (expected == "handover" and got != "list"):
                        wrong += 1
                        tag = "WRONG "
                    else:
                        missed += 1
                        tag = "MISSED"
                    if verbose:
                        print(f"{tag} chat {i} {text!r}: expected {expected}, got {got}")
                if got_lang != lang:
                    bad_lang += 1
                    if verbose:
                        print(f"LANG   chat {i} {text!r}: expected {lang}, got {got_lang}")
                ok += good and got_lang == lang
    res = {"n": n, "accuracy": ok / n, "wrong": wrong, "missed": missed, "lang": bad_lang}
    print(f"\nturns right {ok}/{n} = {ok / n:.0%}   wrong: {wrong}   missed: {missed}   wrong language: {bad_lang}")
    return res


if __name__ == "__main__":
    from experiments import chat_set_6
    chosen = chat_set_6.CHATS
    if "--set7" in sys.argv:
        from experiments import chat_set_7
        chosen = chat_set_7.CHATS
    run(chosen, verbose="-q" not in sys.argv)
