"""Reply builder (Day 4): short replies, exact facts, one fact per line.

Language: "bn" or "en" (never Banglish). Tone: "formal" or "casual".
"""
from app.models import FAQ, Offer, Product
from app.nlp.normalizer import to_bangla_word


def _split(csv: str | None) -> list[str]:
    return [x.strip() for x in (csv or "").split(",") if x.strip()]


def _colors(p: Product, lang: str) -> str:
    colors = _split(p.colors)
    if lang == "bn":
        colors = [to_bangla_word(c) or c for c in colors]
    return ", ".join(colors)


def opener(lang: str, tone: str) -> str:
    if tone == "casual":
        return "জি 😊" if lang == "bn" else "Sure! 😊"
    return ""


def product_facts(p: Product, intents: set[str], lang: str) -> list[str]:
    """Only the facts that were asked. If nothing specific, give price + sizes + stock."""
    wanted = intents & {"price", "size", "color", "stock"} or {"price", "size", "stock"}
    lines = [f"🛍️ {p.name}"]
    bn = lang == "bn"
    if "price" in wanted:
        lines.append(f"দাম: {p.price:,} টাকা" if bn else f"Price: {p.price:,} Taka")
    if "size" in wanted and p.sizes:
        lines.append(f"সাইজ: {', '.join(_split(p.sizes))}" if bn else f"Sizes: {', '.join(_split(p.sizes))}")
    if "color" in wanted and p.colors:
        lines.append(f"কালার: {_colors(p, lang)}" if bn else f"Colors: {_colors(p, lang)}")
    if "stock" in wanted:
        if p.stock > 0:
            lines.append("স্টকে আছে ✅" if bn else "In stock ✅")
        else:
            lines.append("এখন স্টকে নেই ❌" if bn else "Out of stock right now ❌")
    return lines


def product_list(products: list[Product], lang: str) -> list[str]:
    head = "আমাদের কাছে আছে:" if lang == "bn" else "We have:"
    unit = "টাকা" if lang == "bn" else "Taka"
    return [head] + [f"{i}. {p.name} — {p.price:,} {unit}" for i, p in enumerate(products, 1)]


def faq_answer(f: FAQ, lang: str) -> str:
    return f.answer_bn if lang == "bn" else f.answer_en


def offer_line(o: Offer, lang: str) -> str:
    return f"🎁 অফার: {o.details_bn}" if lang == "bn" else f"🎁 Offer: {o.details_en}"


def greeting(lang: str, text: str) -> str:
    t = text.lower()
    salam = "salam" in t or "assalam" in t or "সালাম" in t or "আসসালাম" in t
    if lang == "bn":
        return ("ওয়ালাইকুম আসসালাম! " if salam else "হ্যালো! ") + "কীভাবে সাহায্য করতে পারি?"
    return ("Walaikum Assalam! " if salam else "Hello! ") + "How can I help you?"


def thanks(lang: str) -> str:
    return "ধন্যবাদ! আর কিছু জানতে চাইলে বলবেন। 😊" if lang == "bn" else \
        "Thank you! Let me know if you need anything else. 😊"


def ack(lang: str) -> str:
    return "জি 😊 আর কিছু জানতে চাইলে বলবেন।" if lang == "bn" else \
        "Okay 😊 Let me know if you need anything else."


def ask_which_product(lang: str) -> str:
    return "কোন প্রোডাক্টটার কথা বলছেন? নামটা লিখে পাঠান, প্লিজ।" if lang == "bn" else \
        "Which product do you mean? Please send its name."


def handover(lang: str) -> str:
    return "আপনার মেসেজটা আমাদের টিমের কাছে পাঠিয়েছি। একজন শীঘ্রই উত্তর দেবেন। 🙏" if lang == "bn" else \
        "I've passed your message to our team. Someone will reply soon. 🙏"


def join(lines: list[str]) -> str:
    return "\n".join(line for line in lines if line)
