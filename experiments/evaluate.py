"""Score the bot on the held-out set.

Run:  python -m experiments.evaluate
It prints accuracy, and two kinds of errors:
  wrong   = the bot answered with the WRONG facts (worst: customer is misled)
  missed  = the bot handed over or asked "which one?" when it could answer
"""
import sys
import uuid

from app import models  # noqa: F401
from app.chat_manager import handle_message
from app.db import SessionLocal
from app.models import FAQ, Product, Seller
from experiments import eval_set, eval_set_2, eval_set_3, eval_set_4, eval_set_5

HANDOVER_MARKS = ("টিমের কাছে", "our team")
LIST_MARKS = ("আমাদের কাছে আছে", "We have:", "কোন প্রোডাক্ট", "Which product")
SMALL_MARKS = ("হ্যালো", "Hello", "ওয়ালাইকুম", "Walaikum", "ধন্যবাদ", "Thank",
               "আর কিছু জানতে", "anything else")


def outcome(reply: str, products: dict, faqs: dict) -> str:
    if any(m in reply for m in HANDOVER_MARKS):
        return "handover"
    if any(m in reply for m in LIST_MARKS):
        return "list"
    first = "\n".join(reply.split("\n")[:2])  # line 1 may be a short "Sure! 😊"
    for name in sorted(products, key=len, reverse=True):
        if name in first or f"🛍️ {name}" in reply:  # the product's name opens the reply
            return f"product:{name}"
    for q, (bn, en) in faqs.items():
        if bn in reply or en in reply:
            return f"faq:{q}"
    if any(reply.startswith(m) or m in reply.split("\n")[-1] for m in SMALL_MARKS):
        return "small"
    return "other"


def run(verbose: bool = True, cases=None) -> dict:
    cases = cases or eval_set.CASES
    with SessionLocal() as db:
        seller = db.query(Seller).filter_by(email="demo@shop.local").one()
        products = {p.name: p for p in db.query(Product).filter_by(seller_id=seller.id)}
        faqs = {f.question: (f.answer_bn, f.answer_en) for f in db.query(FAQ).filter_by(seller_id=seller.id)}
        ok = wrong = missed = 0
        for text, expected in cases:
            reply = handle_message(db, seller, "eval-" + uuid.uuid4().hex[:8], text) or ""
            got = outcome(reply, products, faqs)
            if got == expected:
                ok += 1
                continue
            # answered something specific but not the right thing -> "wrong"
            if got.startswith(("product:", "faq:")) or (expected == "handover" and got != "list"):
                wrong += 1
                tag = "WRONG "
            else:
                missed += 1
                tag = "MISSED"
            if verbose:
                print(f"{tag} {text!r}: expected {expected}, got {got}")
    n = len(cases)
    res = {"n": n, "accuracy": ok / n, "wrong": wrong, "missed": missed}
    print(f"\naccuracy {ok}/{n} = {ok / n:.0%}   wrong answers: {wrong}   missed: {missed}")
    return res


if __name__ == "__main__":
    chosen = eval_set.CASES
    if "--set2" in sys.argv:
        chosen = eval_set_2.CASES
    if "--set3" in sys.argv:
        chosen = eval_set_3.CASES
    if "--set4" in sys.argv:
        chosen = eval_set_4.CASES
    if "--set5" in sys.argv:
        chosen = eval_set_5.CASES
    run(verbose="-q" not in sys.argv, cases=chosen)
