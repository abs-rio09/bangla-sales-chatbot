"""Text matcher (Day 4): find the product or FAQ a customer is asking about.

Every query is filtered by seller_id (multi-tenant rule).
Scores are cosine similarity from pgvector: 1.0 = same, 0 = unrelated.
"""
import re
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.config import settings
from app.models import FAQ, Product
from app.nlp.embedder import embed
from app.nlp.intents import content_words
from app.nlp.normalizer import normalize


@dataclass
class Match:
    item: object
    score: float
    hits: int = 0  # how many customer words appear in the product text
    sure: bool = False  # FAQ: the only FAQ that contains the customer's topic word


_TOKEN = re.compile(r"[a-z0-9]+|[\u0980-\u09FF]+")


def _word_in(word: str, tokens: set[str]) -> bool:
    """Whole-word match ("red" must not match "covered"); longer words may also
    match by start ("saree" ~ "sarees", "georgette" ~ "georget")."""
    if word in tokens:
        return True
    return len(word) >= 4 and any(len(t) >= 4 and (t.startswith(word) or word.startswith(t))
                                  for t in tokens)


def _keyword_hits(words: list[str], p: Product) -> int:
    """How many content words appear in the product's name/category/colors/keywords."""
    text = " ".join(filter(None, [p.name, p.category, p.colors, p.keywords])).lower()
    tokens = set(_TOKEN.findall(text)) | set(_TOKEN.findall(normalize(text)))
    return sum(1 for w in words if _word_in(w, tokens) or _word_in(normalize(w), tokens))


def find_products(db: Session, seller_id: int, text: str, limit: int = 5) -> list[Match]:
    """Products that match the content words of the question, best first."""
    words = content_words(text)
    if not words:
        return []
    qvec = embed(" ".join(words))
    distance = Product.embedding.cosine_distance(qvec)
    rows = (
        db.query(Product, distance.label("d"))
        .filter(Product.seller_id == seller_id, Product.is_active.is_(True),
                Product.embedding.is_not(None))
        .order_by(distance)
        .limit(limit * 3)
        .all()
    )
    matches = []
    for p, d in rows:
        score = 1 - float(d)
        hits = _keyword_hits(words, p)
        # Boost a product when the customer's words really appear in it
        score = min(1.0, score + 0.15 * hits)
        if score >= settings.product_threshold:
            matches.append(Match(p, round(score, 3), hits))
    matches.sort(key=lambda m: (m.hits, m.score), reverse=True)
    return matches[:limit]


def find_best_product(db: Session, seller_id: int, text: str) -> Match | None:
    """One clear winner, or None if no match or two products are too close to choose."""
    matches = find_products(db, seller_id, text, limit=2)
    if not matches:
        return None
    if len(matches) == 2:
        a, b = matches
        # ambiguous, e.g. "saree" when the shop has two sarees
        if (a.hits and a.hits == b.hits) or (not a.hits and a.score - b.score < 0.05):
            return None
    return matches[0]


def _faq_hits(words: list[str], f: FAQ) -> int:
    text = " ".join(filter(None, [f.question, f.keywords])).lower()
    text_bn = normalize(text)
    return sum(1 for w in set(words) if len(w) > 2 and (w in text or normalize(w) in text_bn))


def find_faq(db: Session, seller_id: int, text: str, phrases: list[str] | None = None) -> Match | None:
    """Best FAQ. `phrases` = topic words found in the question ("kobe pabo"):
    an FAQ that contains them gets extra score, so the right policy wins."""
    qvec = embed(text)
    distance = FAQ.embedding.cosine_distance(qvec)
    rows = (
        db.query(FAQ, distance.label("d"))
        .filter(FAQ.seller_id == seller_id, FAQ.embedding.is_not(None))
        .order_by(distance)
        .limit(30)  # enough for a full FAQ library: a topic word can lift a lower one
        .all()
    )
    if not rows:
        return None
    words = content_words(text) if settings.faq_keyword_boost else []
    scored = []
    for faq, d in rows:
        score = 1 - float(d)
        if words:
            score += settings.faq_keyword_boost * _faq_hits(words, faq)
        if phrases:
            score += 2 * settings.faq_keyword_boost * _faq_hits(phrases, faq)  # topic words count double
        score = min(1.0, score)
        scored.append(Match(faq, round(score, 3)))
    if phrases:
        # The customer used a topic word ("bidesh", "khule dekhe"): prefer FAQs
        # that contain it over FAQs that only look similar ("delivery").
        topical = [m for m, (faq, _) in zip(scored, rows) if _faq_hits(phrases, faq)]
        if topical:
            best = max(topical, key=lambda m: m.score)
            # only one FAQ has the topic word ("bidesh" -> the abroad FAQ): a strong sign,
            # even when the rest of the words look different ("saudi arab e pathano jabe")
            best.sure = len(topical) == 1
            return best
    return max(scored, key=lambda m: m.score)
