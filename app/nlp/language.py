"""Language and tone detection (Day 3).

detect_language(text) -> "bn" (Bangla script), "banglish" or "en"
detect_tone(text)     -> "casual" or "formal"
reply_language(lang)  -> "bn" or "en"   (never reply in Banglish)
"""
import re

from app.nlp.normalizer import canonical, to_bangla_word

_BN_CHAR = re.compile(r"[ঀ-৿]")
_LATIN_CHAR = re.compile(r"[A-Za-z]")
_LATIN_WORD = re.compile(r"[A-Za-z]+")

# English "glue" words. Product words like "price", "size", "delivery"
# are NOT here, because Banglish speakers use them too ("size ki ache?").
_EN_WORDS = {
    "what", "whats", "is", "are", "the", "a", "an", "how", "much", "many", "do", "does",
    "you", "your", "have", "has", "can", "could", "would", "i", "me", "my", "it", "this",
    "that", "these", "for", "to", "of", "in", "on", "with", "and", "or", "want", "need",
    "please", "when", "where", "will", "get", "there", "any", "which", "available",
    "cost", "costs", "send", "show", "tell", "about", "hello", "thank", "thanks", "yes",
    "no", "not", "be", "am", "was", "from", "inside", "outside", "under", "below", "kindly",
    "another", "only", "one", "more", "some", "give", "information", "info", "other", "all",
    "else", "just", "also", "next", "offers", "details", "sizes", "colors", "takes", "take",
    "long", "price's", "good", "nice", "great", "like", "know", "let", "see", "sure",
    "anything", "about",
}
# Banglish-only words (English words that are also in the word list are excluded below)
_EN_ALSO = _EN_WORDS | {"size", "color", "colour", "stock", "delivery", "offer", "discount",
                        "red", "black", "white", "blue", "green", "yellow", "pink", "ok",
                        "cotton", "silk", "linen", "home", "order", "payment", "return",
                        "exchange", "charge", "body", "map", "piece", "tops", "gown", "pic",
                        "courier", "plz", "pls", "maroon", "e", "o", "ash", "number", "chart"}


def _is_banglish_word(word: str) -> bool:
    w = word.lower()
    return w not in _EN_ALSO and to_bangla_word(w) is not None


def detect_language(text: str) -> str:
    bn_chars = len(_BN_CHAR.findall(text))
    latin_chars = len(_LATIN_CHAR.findall(text))
    if bn_chars and bn_chars >= latin_chars * 0.5:
        return "bn"

    words = _LATIN_WORD.findall(text)
    banglish = sum(_is_banglish_word(w) for w in words)
    english = sum(canonical(w) in _EN_WORDS or w.lower() in _EN_WORDS for w in words)
    if bn_chars and not banglish and not english:
        return "bn"
    if banglish and banglish >= english:  # a tie ("cash on delivery ache") is Banglish
        return "banglish"
    if english > 0:
        return "en"
    return "banglish" if banglish else "en"


def is_language_clear(text: str) -> bool:
    """False for messages like "ok", "price?", "L" that fit any language."""
    if _BN_CHAR.search(text):
        return True
    words = _LATIN_WORD.findall(text)
    return any(_is_banglish_word(w) or w.lower() in _EN_WORDS for w in words)


# Tone markers: words that show a casual or a formal style
_CASUAL = {"apu", "vai", "bhai", "vaiya", "bhaiya", "tumi", "dao", "dekhao", "plz", "pls",
           "hi", "hey", "hlw", "hello", "bro", "sis", "yo", "acha", "accha", "hmm", "tor",
           "আপু", "ভাই", "ভাইয়া", "তুমি", "দাও", "দেখাও", "হাই"}
_FORMAL = {"assalamualaikum", "assalamu", "salam", "apni", "apnar", "kindly", "please",
           "could", "would", "sir", "madam", "dear", "regards", "diben", "bolben",
           "আসসালামু", "সালাম", "আপনি", "আপনার", "দয়া", "স্যার", "ম্যাডাম", "দিবেন", "বলবেন", "জানাবেন"}
_EMOJI = re.compile(r"[\U0001F300-\U0001FAFF☀-➿]")


def detect_tone(text: str) -> str:
    words = re.findall(r"[A-Za-z]+|[ঀ-৿]+", text.lower())
    casual = sum(w in _CASUAL for w in words) + len(_EMOJI.findall(text)) + text.count("!!")
    formal = sum(w in _FORMAL for w in words)
    return "casual" if casual > formal else "formal"


def reply_language(lang: str) -> str:
    """English question -> English reply; Bangla or Banglish -> Bangla reply."""
    return "en" if lang == "en" else "bn"
