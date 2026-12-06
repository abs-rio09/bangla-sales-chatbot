"""Use the FAQ library (app/faq_library.py) for a shop.

Step 1. Export the library to a CSV file you can open in Excel / Google Sheets:
    python -m scripts.faq_library export faq_library.csv
Step 2. Fill every [ ... ] blank with your shop's real facts. Delete rows you don't need.
Step 3. Import it for your shop:
    python -m scripts.faq_library import faq_library.csv --email you@shop.com

Import rules (safe by default):
- A row that still has a blank ([ ] or __) is SKIPPED, so the bot never sends made-up facts.
- If your shop already has an FAQ with the same question, only the keywords are
  merged in (your answer is kept).
"""
import argparse
import csv
import sys

from app import models  # noqa: F401
from app.db import SessionLocal
from app.faq_library import LIBRARY, has_blanks
from app.indexing import index_faq
from app.models import FAQ, Seller

COLUMNS = ["question", "answer_bn", "answer_en", "keywords"]


def merge_keywords(*lists: str) -> str:
    """Join comma lists, dropping repeats, keeping order."""
    seen: dict[str, None] = {}
    for kw in lists:
        for k in (kw or "").split(","):
            if k.strip():
                seen.setdefault(k.strip(), None)
    return ", ".join(seen)


def export_csv(path: str) -> int:
    # utf-8-sig: Excel then shows Bangla correctly
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        for t in LIBRARY:
            w.writerow({k: t[k] for k in COLUMNS})
    return len(LIBRARY)


def import_rows(db, seller_id: int, rows: list[dict]) -> dict:
    """Add filled rows as FAQs. Returns counts: added, merged, skipped (with reasons)."""
    result = {"added": 0, "merged": 0, "skipped": []}
    existing = {f.question.strip().lower(): f for f in db.query(FAQ).filter_by(seller_id=seller_id)}
    for row in rows:
        q = (row.get("question") or "").strip()
        bn = (row.get("answer_bn") or "").strip()
        en = (row.get("answer_en") or "").strip()
        kw = (row.get("keywords") or "").strip()
        if not q:
            continue
        old = existing.get(q.lower())
        if old is not None:
            old.keywords = merge_keywords(old.keywords, kw)
            index_faq(old)
            result["merged"] += 1
            continue
        if not bn or not en or has_blanks(bn) or has_blanks(en):
            result["skipped"].append(f"{q} (answer not filled)")
            continue
        faq = FAQ(seller_id=seller_id, question=q, answer_bn=bn, answer_en=en, keywords=kw)
        index_faq(faq)
        db.add(faq)
        result["added"] += 1
    db.commit()
    return result


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export")
    e.add_argument("path")
    i = sub.add_parser("import")
    i.add_argument("path")
    i.add_argument("--email", required=True, help="the seller's login email")
    args = ap.parse_args()

    if args.cmd == "export":
        n = export_csv(args.path)
        print(f"Wrote {n} FAQ topics to {args.path}. Fill every [ ] blank, then import it.")
        return

    with open(args.path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    with SessionLocal() as db:
        seller = db.query(Seller).filter_by(email=args.email).first()
        if seller is None:
            sys.exit(f"No seller with email {args.email}")
        r = import_rows(db, seller.id, rows)
    print(f"Added {r['added']}, merged keywords into {r['merged']}, skipped {len(r['skipped'])}.")
    for s in r["skipped"]:
        print("  skipped:", s)


if __name__ == "__main__":
    main()
