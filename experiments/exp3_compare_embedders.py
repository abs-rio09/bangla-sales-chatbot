"""Experiment 3: compare text embedders. RUN THIS ON YOUR LAPTOP
(the cloud machine could not download models from Hugging Face).

Setup once:
  pip install sentence-transformers          # ~1-2 GB with PyTorch (CPU)

Run:
  python -m experiments.exp3_compare_embedders

For each embedder it re-indexes the demo shop, runs both held-out sets,
and measures speed. At the end it switches back to "ngram".
"""
import time

from app.config import settings
from app.db import SessionLocal
from app.indexing import reindex_seller
from app.models import Seller
from app.nlp import embedder
from experiments import eval_set, eval_set_2
from experiments.evaluate import run

MODELS = [
    ("ngram", None),
    ("sentence-transformers", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"),
    # 384-dim too, often better on Bangla. Needs "query: " prefix for best results.
    ("sentence-transformers", "intfloat/multilingual-e5-small"),
]


def main() -> None:
    with SessionLocal() as db:
        seller = db.query(Seller).filter_by(email="demo@shop.local").one()
        for backend, model in MODELS:
            settings.embedder = backend
            if model:
                settings.embedding_model = model
                embedder._st_model.cache_clear()
            try:
                reindex_seller(db, seller.id)
            except Exception as e:  # model not installed / download failed
                print(f"SKIP {backend} {model}: {e}")
                continue
            t = time.perf_counter()
            for _ in range(20):
                embedder.embed("lal kurti dam koto")
            ms = (time.perf_counter() - t) * 50
            print(f"\n=== {backend} {model or ''}  ({ms:.1f} ms per embedding)")
            run(verbose=False, cases=eval_set.CASES)
            run(verbose=False, cases=eval_set_2.CASES)
        settings.embedder = "ngram"
        reindex_seller(db, seller.id)


if __name__ == "__main__":
    main()
