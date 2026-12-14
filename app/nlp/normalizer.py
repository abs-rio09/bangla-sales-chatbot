"""Banglish -> Bangla normalizer (Day 3).

Example: "dam koto?" -> "দাম কত?"
Method: split into words, find each Latin word in the word list
(after fixing common spelling variants), keep unknown words as they are.
"""
import re
from functools import lru_cache

from app.nlp.banglish_words import WORDS

_TOKEN = re.compile(r"[A-Za-z0-9]+|[^A-Za-z0-9]+")  # Latin/digit words, or everything else


def canonical(word: str) -> str:
    """Make spelling variants look the same.

    "Daaam" -> "dam", "achhe" -> "ache", "kotoo" -> "koto", "sizee" -> "size"
    """
    w = word.lower()
    w = re.sub(r"(.)\1+", r"\1", w)  # collapse repeated letters: aa->a, hh->h
    return w


# Build the lookup table once, with canonical keys. Keys ending in "_" are
# duplicates kept only for readability in the word list.
_LOOKUP: dict[str, str] = {}
for _k, _v in WORDS.items():
    _LOOKUP.setdefault(canonical(_k.rstrip("_")), _v)


def to_bangla_word(word: str) -> str | None:
    return _LOOKUP.get(canonical(word))


@lru_cache(maxsize=4096)  # pure function, called many times per message: cache it
def normalize(text: str) -> str:
    """Replace every known Banglish word with Bangla. Unknown words stay."""
    out = []
    for tok in _TOKEN.findall(text):
        if tok[0].isascii() and tok[0].isalnum():
            bn = to_bangla_word(tok)
            out.append(bn if bn else tok)
        else:
            out.append(tok)
    return "".join(out)
