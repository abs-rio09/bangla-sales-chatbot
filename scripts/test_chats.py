"""30 test chats in Bangla, Banglish and English (Day 7).

Runs each question against the demo shop and prints PASS/FAIL.
Run:  python -m scripts.seed_demo && python -m scripts.test_chats
"""
import uuid

from app import models  # noqa: F401
from app.chat_manager import handle_message
from app.db import SessionLocal
from app.models import Seller

# (question, text that must be in the reply)
CASES = [
    # --- Banglish ---
    ("lal kurti dam koto", "1,250 টাকা"),
    ("red kurti size ki ki ache", "S, M, L, XL"),
    ("blue kurti stock e ache?", "স্টকে আছে"),
    ("black kurti ache?", "স্টকে নেই"),
    ("pink 3 piece er dam koto", "2,350 টাকা"),
    ("jamdani shari koto taka", "4,500 টাকা"),
    ("borka dekhan", "Black Abaya Borka"),
    ("hijab er color ki ki", "কালো, সাদা"),
    ("delivery charge koto", "120 টাকা"),
    ("kobe pabo", "1-2 দিন"),
    ("cash on delivery ache?", "ক্যাশ অন ডেলিভারি আছে"),
    ("bkash e payment kora jabe?", "বিকাশ"),
    ("return kora jabe?", "3 দিনের মধ্যে"),
    ("1000 takar niche ki ache", "Cotton Hijab"),
    ("human chai", "টিমের কাছে"),
    # --- Bangla ---
    ("লাল কুর্তির দাম কত?", "1,250 টাকা"),
    ("ঢাকার বাইরে ডেলিভারি চার্জ কত?", "120 টাকা"),
    ("কাতান শাড়ি আছে?", "Katan Silk Saree"),
    ("ওড়নার দাম কত", "450 টাকা"),
    ("আসসালামু আলাইকুম", "ওয়ালাইকুম আসসালাম"),
    ("অফার আছে?", "অফার"),
    ("সাইজ চার্ট দেন", "S: 34"),
    # --- English ---
    ("What is the price of the red cotton kurti?", "Price: 1,250 Taka"),
    ("How much is the katan silk saree?", "5,200 Taka"),
    ("Is the black abaya available?", "In stock"),
    ("What sizes does the pink three-piece have?", "M, L, XL, XXL"),
    ("What is the delivery charge outside Dhaka?", "120 Taka"),
    ("Do you have cash on delivery?", "cash on delivery"),
    ("How do I order?", "name, address, phone"),
    ("Can I talk to a human?", "our team"),
]


def main() -> None:
    passed = 0
    with SessionLocal() as db:
        seller = db.query(Seller).filter_by(email="demo@shop.local").first()
        if not seller:
            print("Run first: python -m scripts.seed_demo")
            return
        for i, (q, must) in enumerate(CASES, 1):
            reply = handle_message(db, seller, "check-" + uuid.uuid4().hex[:8], q) or ""
            ok = must in reply
            passed += ok
            print(f"{'PASS' if ok else 'FAIL'} {i:2}. {q}")
            if not ok:
                print("        expected:", must)
                print("        got     :", reply.replace("\n", " | "))
    print(f"\n{passed}/{len(CASES)} passed")


if __name__ == "__main__":
    main()
