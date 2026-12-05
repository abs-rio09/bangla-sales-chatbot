"""Fix customer typos using the shop's own words ("jamdni" -> "jamdani").

Only Latin words of 4+ letters that are not already known are changed,
and only when they are very close to a shop word (similarity >= 85%).
"""
import re
import time

from rapidfuzz import fuzz, process
from sqlalchemy.orm import Session

from app.models import FAQ, Product
from app.nlp.banglish_words import WORDS

_CACHE: dict[int, tuple[float, list[str]]] = {}
_TTL = 300  # seconds: new products are picked up within 5 minutes
_LATIN = re.compile(r"[a-z]+")
_KNOWN = {w.rstrip("_") for w in WORDS}

# Common English words: never "fix" these ("nice" must not become "niche")
_ENGLISH = set("""
about above after again also another any anything available back because been before best
better big black blue both bring brown buy call came can cheap color colour come could cost
dark days deliver delivery dhaka does done each else even every everything exact fast find
fine first free from full give good great green have hello help here high home hope how
just keep kind know large last later like little long look looking love made make many
match maybe more most much need nice night only order other please pretty price quality
quick ready real really right same send ship shipping show size small some something
soon sorry still such sure take tell than thank thanks that their them then there these
they thing think this those time today tomorrow total very wait want watch week well what
when where which white while will wish with without would yellow your yours
""".split())


def shop_vocab(db: Session, seller_id: int) -> list[str]:
    """Words from this seller's products and FAQs (4+ letters): the only fix targets."""
    hit = _CACHE.get(seller_id)
    if hit and time.monotonic() - hit[0] < _TTL:
        return hit[1]
    words: set[str] = set()
    for p in db.query(Product).filter_by(seller_id=seller_id):
        words |= set(_LATIN.findall(" ".join(filter(None, [p.name, p.category, p.colors, p.keywords])).lower()))
    for f in db.query(FAQ).filter_by(seller_id=seller_id):
        words |= set(_LATIN.findall(" ".join(filter(None, [f.question, f.keywords])).lower()))
    vocab = sorted(w for w in words if len(w) >= 4)
    _CACHE[seller_id] = (time.monotonic(), vocab)
    return vocab


def fix_spelling(db: Session, seller_id: int, text: str) -> str:
    vocab = shop_vocab(db, seller_id)
    known = set(vocab)

    def repl(m: re.Match) -> str:
        w = m.group(0)
        low = w.lower()
        if len(low) < 4 or low in known or low in _KNOWN or low in _ENGLISH:
            return w
        best = process.extractOne(low, vocab, scorer=fuzz.ratio, score_cutoff=85)
        return best[0] if best else w

    return re.sub(r"[A-Za-z]+", repl, text)
