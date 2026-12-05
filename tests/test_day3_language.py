"""Day 3: language, tone and Banglish normalizer."""
import pytest

from app.nlp.language import detect_language, detect_tone, reply_language
from app.nlp.normalizer import normalize

# 20+ test sentences (the plan's "done when" check)
LANG_CASES = [
    ("dam koto", "banglish"),
    ("Dam koto apu?", "banglish"),
    ("ei kurti ta ki stock e ache?", "banglish"),
    ("size ki ki ache", "banglish"),
    ("delivery charge koto dhakar baire", "banglish"),
    ("ar onno color ache?", "banglish"),
    ("human chai", "banglish"),
    ("kobe pabo?", "banglish"),
    ("lal ta dekhan plz", "banglish"),
    ("price koto?", "banglish"),
    ("দাম কত?", "bn"),
    ("এই কুর্তিটা কি স্টকে আছে?", "bn"),
    ("ঢাকার বাইরে ডেলিভারি চার্জ কত", "bn"),
    ("আপু L সাইজ আছে?", "bn"),
    ("আসসালামু আলাইকুম, দাম জানাবেন", "bn"),
    ("What is the price?", "en"),
    ("Is this available in size M?", "en"),
    ("How much is the delivery charge outside Dhaka?", "en"),
    ("Do you have it in red?", "en"),
    ("Can I talk to a human please", "en"),
    ("how many days for delivery", "en"),
    ("Hello", "en"),
]


@pytest.mark.parametrize("text,expected", LANG_CASES)
def test_language(text, expected):
    assert detect_language(text) == expected


def test_reply_language_never_banglish():
    assert reply_language("banglish") == "bn"
    assert reply_language("bn") == "bn"
    assert reply_language("en") == "en"


@pytest.mark.parametrize("text,expected", [
    ("dam koto", "দাম কত"),
    ("Daaam kotoo?", "দাম কত?"),
    ("size ki ache", "সাইজ কি আছে"),
    ("ar onno color ache?", "আর অন্য কালার আছে?"),
    ("kurti ta koto taka", "কুর্তি টা কত টাকা"),
    ("delivery charge koto", "ডেলিভারি চার্জ কত"),
])
def test_normalize(text, expected):
    assert normalize(text) == expected


def test_normalize_keeps_bangla_and_unknown_words():
    assert normalize("দাম কত") == "দাম কত"
    assert normalize("xyzq dam") == "xyzq দাম"


@pytest.mark.parametrize("text,expected", [
    ("dam koto apu?", "casual"),
    ("hi bhai size dao", "casual"),
    ("Assalamualaikum, dam ta janaben", "formal"),
    ("Could you please tell me the price?", "formal"),
    ("আপনার দাম কত বলবেন?", "formal"),
    ("আপু দাম কত 😊", "casual"),
])
def test_tone(text, expected):
    assert detect_tone(text) == expected
