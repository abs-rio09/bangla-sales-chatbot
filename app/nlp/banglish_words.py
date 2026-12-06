"""Banglish -> Bangla word list for online clothing shop chats.

Add new words here when you see customers use them.
Spelling variants are handled by canonical() in normalizer.py
(e.g. "daam", "daaam" and "dam" all match the key "dam"),
so one key per word is usually enough.
"""

WORDS: dict[str, str] = {
    # --- questions ---
    "ki": "কি", "kii": "কি",
    "koto": "কত", "kto": "কত", "koyta": "কয়টা", "koita": "কয়টা",
    "kemon": "কেমন", "kobe": "কবে", "kothay": "কোথায়", "kothai": "কোথায়",
    "keno": "কেন", "kivabe": "কিভাবে", "kibhabe": "কিভাবে", "kon": "কোন", "konta": "কোনটা",
    "naki": "নাকি",
    # --- price / money ---
    "dam": "দাম", "dham": "দাম", "taka": "টাকা", "takar": "টাকার", "tk": "টাকা", "dami": "দামি",
    "komdami": "কমদামি", "kom": "কম", "beshi": "বেশি", "besi": "বেশি",
    "discount": "ডিসকাউন্ট", "offer": "অফার", "charge": "চার্জ",
    # --- stock ---
    "ache": "আছে", "ase": "আছে", "asey": "আছে", "nai": "নাই", "nei": "নেই",
    "pawa": "পাওয়া", "pabo": "পাবো", "paben": "পাবেন", "jabe": "যাবে",
    "stock": "স্টক", "available": "অ্যাভেইলেবল",
    # --- size / color ---
    "size": "সাইজ", "saiz": "সাইজ", "map": "মাপ", "lomba": "লম্বা", "body": "বডি",
    "rong": "রং", "rang": "রং", "color": "কালার", "colour": "কালার", "kalar": "কালার",
    "lal": "লাল", "kalo": "কালো", "sada": "সাদা", "nil": "নীল", "sobuj": "সবুজ",
    "holud": "হলুদ", "golapi": "গোলাপি", "pink": "পিংক", "meron": "মেরুন", "maroon": "মেরুন",
    "komla": "কমলা", "beguni": "বেগুনি", "ash": "অ্যাশ", "red": "লাল", "black": "কালো",
    "white": "সাদা", "blue": "নীল", "green": "সবুজ", "yellow": "হলুদ",
    # --- products (women's clothing) ---
    "kurti": "কুর্তি", "kameez": "কামিজ", "kamiz": "কামিজ", "salwar": "সালোয়ার",
    "selwar": "সালোয়ার", "saree": "শাড়ি", "sari": "শাড়ি", "shari": "শাড়ি",
    "orna": "ওড়না", "urna": "ওড়না", "dupatta": "ওড়না", "borka": "বোরকা", "borkha": "বোরকা",
    "abaya": "আবায়া", "hijab": "হিজাব", "threepiece": "থ্রি-পিস", "3piece": "থ্রি-পিস",
    "twopiece": "টু-পিস", "2piece": "টু-পিস", "piece": "পিস", "pis": "পিস",
    "lehenga": "লেহেঙ্গা", "gown": "গাউন", "tops": "টপস", "jama": "জামা", "kapor": "কাপড়",
    "cotton": "কটন", "silk": "সিল্ক", "georgette": "জর্জেট", "linen": "লিনেন",
    "jamdani": "জামদানি", "katan": "কাতান",
    # --- delivery ---
    "delivery": "ডেলিভারি", "deliveri": "ডেলিভারি", "cod": "ক্যাশ অন ডেলিভারি",
    "dhaka": "ঢাকা", "dhakar": "ঢাকার", "baire": "বাইরে", "vitore": "ভিতরে", "bhitore": "ভিতরে",
    "vitor": "ভিতর", "bhitor": "ভিতর", "din": "দিন", "dine": "দিনে", "courier": "কুরিয়ার",
    "home": "হোম", "pathan": "পাঠান", "pathaben": "পাঠাবেন", "pathabo": "পাঠাবো",
    "lagbe": "লাগবে", "lage": "লাগে", "lagche": "লাগছে",
    # --- people / politeness ---
    "apu": "আপু", "apa": "আপা", "vai": "ভাই", "bhai": "ভাই", "vaiya": "ভাইয়া", "bhaiya": "ভাইয়া",
    "apni": "আপনি", "apnar": "আপনার", "apnara": "আপনারা", "tumi": "তুমি", "ami": "আমি",
    "amar": "আমার", "amake": "আমাকে", "amra": "আমরা",
    "dhonnobad": "ধন্যবাদ", "thanks": "ধন্যবাদ", "ok": "ওকে", "accha": "আচ্ছা", "acha": "আচ্ছা",
    "hmm": "হুম", "ji": "জি", "jii": "জি", "hae": "হ্যাঁ", "ha": "হ্যাঁ", "hya": "হ্যাঁ",
    "na": "না", "salam": "সালাম", "assalamualaikum": "আসসালামু আলাইকুম",
    "assalamu": "আসসালামু", "alaikum": "আলাইকুম", "manush": "মানুষ", "lok": "লোক",
    # --- verbs / common words ---
    "chai": "চাই", "chaai": "চাই", "nibo": "নিবো", "nite": "নিতে", "kinbo": "কিনবো",
    "kinte": "কিনতে", "dekhan": "দেখান", "dekhao": "দেখাও", "dekhte": "দেখতে",
    "den": "দেন", "dao": "দাও", "din_": "দিন", "dite": "দিতে", "diben": "দিবেন",
    "hobe": "হবে", "hoy": "হয়", "hoi": "হয়", "korbo": "করবো", "korte": "করতে",
    "koren": "করেন", "bolen": "বলেন", "bolben": "বলবেন", "bolte": "বলতে", "jante": "জানতে",
    "janan": "জানান", "janaben": "জানাবেন", "kotha": "কথা", "ar": "আর", "aro": "আরো", "onno": "অন্য",
    "ekta": "একটা", "ekti": "একটি", "duita": "দুইটা", "eta": "এটা", "eita": "এইটা",
    "oita": "ওইটা", "ota": "ওটা", "ei": "এই", "oi": "ওই", "ta": "টা", "ti": "টি",
    "er": "এর", "e": "এ", "o": "ও", "ki_": "কি", "jonno": "জন্য", "theke": "থেকে",
    "moddhe": "মধ্যে", "niche": "নিচে", "upore": "উপরে", "valo": "ভালো", "bhalo": "ভালো",
    "sundor": "সুন্দর", "notun": "নতুন", "pic": "ছবি", "chobi": "ছবি", "chhobi": "ছবি",
    "plz": "প্লিজ", "pls": "প্লিজ", "please": "প্লিজ", "ekhon": "এখন", "aj": "আজ",
    "kal": "কাল", "return": "রিটার্ন", "ferot": "ফেরত", "bodlano": "বদলানো", "exchange": "এক্সচেঞ্জ",
    "koydin": "কয়দিন", "koidin": "কয়দিন", "pete": "পেতে", "pay": "পে", "jay": "যায়",
    "dewa": "দেওয়া", "deya": "দেওয়া", "parbo": "পারবো", "kokhon": "কখন", "kora": "করা",
    "hole": "হলে", "pochondo": "পছন্দ", "ase_": "আছে", "tumader": "তোমাদের",
    "apnader": "আপনাদের", "shop": "শপ", "dokan": "দোকান",
    "payment": "পেমেন্ট", "bkash": "বিকাশ", "nagad": "নগদ", "order": "অর্ডার",
    # --- added 2026-12-06 from common F-commerce questions (FAQ library) ---
    "bikash": "বিকাশ", "bekash": "বিকাশ", "rocket": "রকেট", "advance": "অ্যাডভান্স",
    "number": "নম্বর", "nambar": "নম্বর", "nombor": "নম্বর", "phone": "ফোন", "mobile": "মোবাইল",
    "korle": "করলে", "dile": "দিলে", "nile": "নিলে", "asle": "আসলে", "ashle": "আসলে",
    "kalke": "কালকে", "ajke": "আজকে", "somoy": "সময়", "shomoy": "সময়",
    "delivary": "ডেলিভারি", "dilivery": "ডেলিভারি", "delevery": "ডেলিভারি",
    "chobir": "ছবির", "moto": "মতো", "mil": "মিল", "sathe": "সাথে", "shathe": "সাথে",
    "khule": "খুলে", "dekhe": "দেখে", "parcel": "পার্সেল", "porcel": "পার্সেল",
    "maan": "মান", "kaporer": "কাপড়ের", "quality": "কোয়ালিটি", "kualiti": "কোয়ালিটি",
    "selai": "সেলাই", "shelai": "সেলাই", "readymade": "রেডিমেড", "unstitched": "আনস্টিচ",
    "bidesh": "বিদেশ", "bideshe": "বিদেশে", "desh": "দেশ", "desher": "দেশের",
    "thikana": "ঠিকানা", "address": "ঠিকানা", "chart": "চার্ট", "maper": "মাপের",
    "choto": "ছোট", "boro": "বড়", "vul": "ভুল", "bhul": "ভুল", "niyom": "নিয়ম", "niom": "নিয়ম",
    "cancel": "ক্যানসেল", "outlet": "আউটলেট", "showroom": "শোরুম",
    "khoroch": "খরচ", "khorch": "খরচ", "ogrim": "অগ্রিম", "agrim": "অগ্রিম", "kemne": "কিভাবে",
}
