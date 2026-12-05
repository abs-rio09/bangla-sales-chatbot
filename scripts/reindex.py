"""Re-make embeddings for all sellers (run after changing EMBEDDER in .env).

Run:  python -m scripts.reindex
"""
from app import models  # noqa: F401
from app.db import SessionLocal
from app.indexing import reindex_seller
from app.models import Seller


def main() -> None:
    with SessionLocal() as db:
        for s in db.query(Seller).all():
            n_p, n_f = reindex_seller(db, s.id)
            print(f"{s.name}: {n_p} products, {n_f} FAQs re-indexed")


if __name__ == "__main__":
    main()
