"""Make and save embeddings for products and FAQs (Day 4).

Call these whenever a product or FAQ is added or edited, so the bot can find it.
"""
from sqlalchemy.orm import Session

from app.models import FAQ, Product
from app.nlp.embedder import embed


def product_text(p: Product) -> str:
    return " ".join(filter(None, [p.name, p.category, p.colors, p.keywords]))


def faq_text(f: FAQ) -> str:
    return " ".join(filter(None, [f.question, f.keywords]))


def index_product(p: Product) -> None:
    p.embedding = embed(product_text(p))


def index_faq(f: FAQ) -> None:
    f.embedding = embed(faq_text(f))


def reindex_seller(db: Session, seller_id: int) -> tuple[int, int]:
    products = db.query(Product).filter_by(seller_id=seller_id).all()
    faqs = db.query(FAQ).filter_by(seller_id=seller_id).all()
    for p in products:
        index_product(p)
    for f in faqs:
        index_faq(f)
    db.commit()
    return len(products), len(faqs)
