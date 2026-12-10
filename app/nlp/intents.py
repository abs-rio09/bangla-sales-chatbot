"""Find what the customer is asking about (Day 4).

Works on both the raw text and the Bangla-normalized text, so
"dam koto", "দাম কত" and "price?" all give the "price" intent.
"""
import re

from app.nlp.normalizer import normalize

# intent -> trigger words/phrases (lowercase English/Banglish, and Bangla)
INTENT_WORDS: dict[str, list[str]] = {
    # order status / complaints: the bot can't check these -> seller (handover)
    "order_issue": ["paini", "pai ni", "aseni", "ase nai", "ashe nai", "asheni", "track",
                    "tracking", "order status", "where is my", "damaged", "broken", "nosto",
                    "chera", "complain", "complaint", "refund", "পাইনি", "আসেনি", "ট্র্যাক",
                    "নষ্ট", "ছেঁড়া", "অভিযোগ",
                    # cancel / wrong item: the seller must act on a real order
                    "cancel", "cancel korte", "batil", "ক্যানসেল", "বাতিল",
                    "bhul product", "vul product", "wrong product", "wrong item", "ভুল প্রোডাক্ট"],
    # business asks (wholesale, reselling, jobs): the seller decides -> handover
    "business": ["wholesale", "bulk", "reseller", "resell", "paikari", "pikari", "kaj korte chai",
                 "job", "chakri", "পাইকারি", "রিসেলার", "চাকরি"],
    "human": ["human", "manush", "real person", "agent", "admin", "seller er sathe",
              "call dao", "call den", "kotha bolte", "talk to", "মানুষ", "কথা বলতে", "এডমিন"],
    "price": ["price", "dam", "cost", "how much", "koto taka", "rate", "দাম", "মূল্য", "কত টাকা"],
    "size": ["size", "saiz", "measurement", "map", "সাইজ", "মাপ"],
    "color": ["color", "colour", "rong", "kalar", "রং", "কালার"],
    "stock": ["stock", "available", "ache", "ase", "pawa jabe", "স্টক", "আছে", "পাওয়া যাবে"],
    "delivery": ["delivery", "deliver", "courier", "shipping", "kobe pabo", "koto din",
                 "koydin", "koidin", "koy din", "koi din", "kotodin", "diner moddhe", "how long",
                 "how many days", "when will i get", "pouchabe", "pouchbe", "hate pabo", "koto somoy",
                 "home delivery", "charge", "khoroch", "khorch", "fee", "চার্জ", "খরচ",
                 "kalke pabo", "kal pabo", "ajke pabo", "aj pabo", "কালকে পাবো", "কাল পাবো", "আজ পাবো",
                 "ডেলিভারি", "কুরিয়ার", "কবে পাবো", "কত দিন", "কয় দিন", "কয়দিন", "দিনের মধ্যে",
                 "পৌঁছাবে", "হাতে পাবো", "কত সময়"],
    "payment": ["payment", "pay", "bkash", "bikash", "nagad", "rocket", "advance", "cash",
                "cash on delivery", "cod", "hate peye", "hate pawar por", "হাতে পেয়ে",
                "ogrim", "agrim", "অগ্রিম",
                "পেমেন্ট", "বিকাশ", "নগদ", "রকেট", "অ্যাডভান্স"],
    "return": ["return", "ferot", "exchange", "bodlano", "bodle", "bodlate", "change kora",
               "রিটার্ন", "ফেরত", "এক্সচেঞ্জ", "বদলানো", "বদলে"],
    "hours": ["kokhon", "open", "khola", "opening", "office time", "কখন", "খোলা"],
    # extra shop-policy topics (see app/faq_library.py)
    "check": ["khule", "khule dekhe", "check kore", "check korbo", "check kora", "dekhe nite",
              "check before", "open the parcel", "খুলে", "চেক করা", "চেক করে", "দেখে নিতে"],
    "quality": ["quality", "kaporer maan", "maan kemon", "kapor kemon", "fabric quality",
                "কোয়ালিটি", "কাপড়ের মান", "মান কেমন", "কাপড় কেমন"],
    "contact": ["phone", "mobile", "contact", "whatsapp", "imo", "ফোন", "মোবাইল", "যোগাযোগ",
                "হোয়াটসঅ্যাপ"],
    "abroad": ["bidesh", "bideshe", "abroad", "international", "outside bangladesh", "desher baire",
               "dubai", "uk", "usa", "saudi", "malaysia", "singapore", "qatar", "oman", "kuwait",
               "italy", "canada", "australia", "london", "বিদেশ", "দেশের বাইরে"],
    "stitch": ["stitched", "unstitched", "stitch", "selai", "readymade", "ready made",
               "সেলাই", "আনস্টিচ", "রেডিমেড"],
    "shop": ["outlet", "showroom", "address", "thikana", "location", "shop kothay",
             "আউটলেট", "শোরুম", "ঠিকানা"],
    "offer": ["offer", "discount", "sale", "অফার", "ডিসকাউন্ট", "ছাড়"],
    # (price words like "niche"/"under" + a number are handled by price_limit())
    "search": ["dekhan", "dekhao", "show", "collection", "ki ki ache", "list",
               "দেখান", "দেখাও", "কালেকশন"],
    # short follow-ups: "ar?", "aro ache?", "another offer", "only one?"
    "more": ["ar", "aro", "arо", "more", "another", "next", "else", "only one", "just one",
             "ekta e", "ektai", "shudhu ekta", "sudhu ekta", "ar ki", "aro ki",
             "আর", "আরো", "আরও", "আর কি", "শুধু একটা", "একটাই"],
    "greeting": ["hi", "hello", "hey", "hlw", "salam", "assalamualaikum", "assalamu",
                 "হাই", "হ্যালো", "সালাম", "আসসালামু"],
    "thanks": ["thanks", "thank you", "thank u", "thanku", "tnq", "ty", "thx", "tnx", "thanx",
               "dhonnobad", "ধন্যবাদ", "thank"],
    "ack": ["ok", "okay", "hmm", "accha", "acha", "thik ache", "আচ্ছা", "ঠিক আছে", "হুম"],
}

# Words that carry no product meaning. Removed before product matching,
# so "lal kurti dam koto" -> "lal kurti".
STOP_WORDS = set("""
ki kii koto kemon kobe kothay keno kon konta ta ti ar aro e o er ei oi eta eita oita
ache ase nai nei hobe hoy jabe pabo paben chai lagbe den dao din dite diben bolen janan
apu apa vai bhai vaiya bhaiya apni apnar ami amar amake plz pls please ekta ekti
is are the a an what how much many do does you your have has can i me my it this that
for to of in on with and or want need there any which please tell about show
price dam cost size color colour rong kalar stock available delivery charge taka tk
koto din onno other another plz ok hi hello salam hey hlw assalamualaikum assalamu
alaikum walaikum thanks thank thx tnx thanx dhonnobad hmm accha acha okay thik takar under below
niche moddhe dekhan dekhao list collection so very lot much u ty tnq thanku
more another next else only one just some give information info details detail all also too
offer offers ekta ektai shudhu sudhu matro sob kichu tar tir
first second third fourth fifth prothom ditio dwitio tritio
""".split())
_STOP_BN = {normalize(w) for w in STOP_WORDS} | {
    "কি", "কত", "আছে", "এর", "টা", "টি", "দাম", "সাইজ", "কালার", "রং", "স্টক", "আর", "অন্য",
    "ডেলিভারি", "চার্জ", "টাকা", "আপু", "ভাই", "আপনার", "এই", "ওই", "একটা", "কেমন", "হবে",
    "পাওয়া", "যাবে", "দিন", "চাই", "লাগবে", "জানাবেন", "বলবেন", "প্লিজ", "আসসালামু", "আলাইকুম",
    "আরো", "আরও", "শুধু", "একটাই", "অফার", "প্রথম", "দ্বিতীয়", "তৃতীয়",
}

_WORD = re.compile(r"[a-z0-9]+|[ঀ-৿]+")


def _has(text: str, phrase: str) -> bool:
    if re.fullmatch(r"[a-z0-9 ]+", phrase):  # Latin: match whole words only
        return re.search(rf"\b{re.escape(phrase)}\b", text) is not None
    return phrase in text


_ORDER_WORDS = ("order", "parcel", "porcel", "অর্ডার", "পার্সেল")
_WHERE_WORDS = ("koi", "kothay", "kothai", "কই", "কোথায়")


def detect_intents(text: str) -> set[str]:
    raw = text.lower()
    bn = normalize(text).lower()
    found = set()
    for intent, words in INTENT_WORDS.items():
        if any(_has(raw, w) or _has(bn, w) for w in words):
            found.add(intent)
    # "amar order ta koi?" = where is my order -> order_issue
    if any(w in raw or w in bn for w in _ORDER_WORDS) and \
            any(_has(raw, w) or _has(bn, w) for w in _WHERE_WORDS):
        found.add("order_issue")
    # a more specific topic wins over the general one:
    # "uk te delivery hobe?" is about going abroad, not the delivery charge;
    # "parcel khule dekhe taka dibo" is about checking, not payment;
    # "bkash number din" is payment, not the shop's phone number
    if found & {"abroad", "check"}:
        found -= {"delivery", "payment"}
    # "phone e order korte chai" = wants to order, not our phone number
    if "payment" in found or any(w in raw or w in bn for w in _ORDER_WORDS):
        found.discard("contact")
    # "ar onno color ache?" is a color question, not a stock question
    if "stock" in found and found & {"color", "size"}:
        found.discard("stock")
    return found


_BN_SUFFIXES = ("গুলো", "টার", "টির", "টা", "টি", "ের", "এর", "র", "কে", "তে")
_LATIN_SUFFIXES = ("ta", "ti", "er", "r")


def stem(word: str) -> str:
    """Remove one common ending: "ওড়নার" -> "ওড়না", "kurtita" -> "kurti"."""
    if re.fullmatch(r"[\u0980-\u09FF]+", word):
        for suf in _BN_SUFFIXES:
            if word.endswith(suf) and len(word) - len(suf) >= 2:
                return word[: -len(suf)]
        return word
    for suf in _LATIN_SUFFIXES:
        base = word[: -len(suf)]
        # only when the base is a known word, so "flower" stays "flower"
        if word.endswith(suf) and len(base) >= 3 and normalize(base) != base:
            return base
    return word


# Intents answered from FAQs (shop policies), not from one product
FAQ_TOPICS = {"delivery", "payment", "return", "hours",
              "check", "quality", "contact", "abroad", "stitch", "shop"}

# One word per topic that the library FAQ's keywords contain, so a short trigger
# ("uk", "imo") still points to the right FAQ.
TOPIC_ANCHORS = {"abroad": "bidesh", "check": "khule", "contact": "phone",
                 "quality": "quality", "stitch": "selai", "shop": "address"}


def matched_phrases(text: str, intents: set[str]) -> list[str]:
    """The trigger words that were found, e.g. ["kobe pabo"] for delivery."""
    raw, bn = text.lower(), normalize(text).lower()
    found = [w for i in intents for w in INTENT_WORDS.get(i, []) if _has(raw, w) or _has(bn, w)]
    return found + [TOPIC_ANCHORS[i] for i in intents if i in TOPIC_ANCHORS]


def content_words(text: str) -> list[str]:
    """Words left after removing question/stop words: usually the product."""
    words = [stem(w) for w in _WORD.findall(text.lower())]
    return [w for w in words if w not in STOP_WORDS and w not in _STOP_BN
            and normalize(w) not in _STOP_BN and not w.isdigit()
            and not _SIZE_WORD.fullmatch(w)]


# size tokens like "l", "xl", "2xl" are not product names
_SIZE_WORD = re.compile(r"xxs|xs|s|m|l|xl|xxl|xxxl|[2-5]xl")


def price_limit(text: str) -> int | None:
    """'1000 takar niche' / 'under 1500' / '২০০০ টাকার মধ্যে' -> the number."""
    bn_digits = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
    t = text.translate(bn_digits).lower()
    m = re.search(r"(\d{3,6})", t)
    if m and any(_has(t, w) or _has(normalize(t), w)
                 for w in ["under", "below", "niche", "moddhe", "er moddhe", "নিচে", "মধ্যে", "কম"]):
        return int(m.group(1))
    return None


_ORDINALS = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5,
             "prothom": 1, "ditio": 2, "dwitio": 2, "tritio": 3,
             "প্রথম": 1, "দ্বিতীয়": 2, "তৃতীয়": 3, "চতুর্থ": 4, "পঞ্চম": 5}


def picked_number(text: str) -> int | None:
    """'2 number ta', '1 no', 'প্রথমটা', 'the second one' -> 2 / 1 / 1 / 2.

    Only for choosing from a list the bot just showed. A bare digit must be the whole
    message, or come with a 'number' word, so '3 din' or '1250' don't count.
    """
    t = text.lower().strip().translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789"))
    for word, n in _ORDINALS.items():
        if re.search(rf"(?:^|\s){word}", t):
            return n
    if re.fullmatch(r"[1-9][.)]?\s*(?:ta|ti|টা|টি)?\s*\??", t):
        return int(t[0])
    m = re.search(r"(?:^|\s)(?:number|no\.?|নম্বর|নং)\s*([1-9])(?=\s|$|[?।!.,])", t) or \
        re.search(r"(?:^|\s)([1-9])\s*(?:number|no|nong|nombor|nambar|নম্বর|নং)(?=\s|$|[?।!.,]|টা|টি|ta|ti|tar|er)", t) or \
        re.search(r"(?:^|\s)([1-9])\s*(?:ta|ti|tar|tir|টা|টি|টার|টির)(?=\s|$|[?।!.,])", t)
    return int(m.group(1)) if m else None
