"""Spelling fix must fix shop words and leave normal words alone."""
import pytest

from app.db import SessionLocal
from app.models import Seller
from app.nlp.spelling import _CACHE, fix_spelling
from scripts.seed_demo import DEMO_EMAIL, main as seed_demo


@pytest.fixture(scope="module")
def sid():
    seed_demo()
    _CACHE.clear()
    with SessionLocal() as db:
        yield db, db.query(Seller).filter_by(email=DEMO_EMAIL).one().id


@pytest.mark.parametrize("wrong,right", [("jamdni", "jamdani"), ("sharee", "saree"),
                                         ("georget", "georgette"), ("chifon", "chiffon")])
def test_fixes_typos(sid, wrong, right):
    db, s = sid
    assert fix_spelling(db, s, wrong) == right


@pytest.mark.parametrize("text", ["show me something nice", "Do you have it in red",
                                  "please send pics", "dam koto", "ki ki ache", "hello apu"])
def test_leaves_normal_words(sid, text):
    db, s = sid
    assert fix_spelling(db, s, text) == text
