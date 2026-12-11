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


def _pick(options: list[str], turn: int) -> str:
    """Rotate between a few wordings, so the bot doesn't repeat itself word for word."""
    return options[turn % len(options)]


def _next_question(p: Product, asked: set[str], lang: str, turn: int) -> str:
    """One short, friendly follow-up question that moves the chat forward."""
    bn = lang == "bn"
    if p.stock <= 0:
        return "অন্য কোনো ডিজাইন দেখাবো?" if bn else "Shall I show you something similar?"
    if asked == {"price"}:
        if p.sizes or p.colors:
            return _pick(["সাইজ বা কালার জানতে চান?", "কোন সাইজ লাগবে জানালে দেখে দিচ্ছি 😊"]
                         if bn else ["Would you like to know the sizes or colors?",
                                     "Tell me your size and I'll check it for you 😊"], turn)
    if asked == {"size"} and p.sizes:
        return _pick(["আপনার কোন সাইজটা লাগবে?", "কোন সাইজটা নিবেন?"]
                     if bn else ["Which size do you need?", "Which size would you like?"], turn)
    if asked == {"color"} and p.colors:
        return _pick(["কোন কালারটা পছন্দ হয়েছে?", "কোন কালারটা নিবেন?"]
                     if bn else ["Which color do you like?", "Which color would you like?"], turn)
    if asked == {"stock"}:
        return "দাম বা সাইজ জানতে চান?" if bn else "Would you like to know the price or sizes?"
    return _pick(["আর কিছু জানতে চাইলে বলবেন 😊", "অর্ডার করতে চাইলে জানাবেন 😊"]
                 if bn else ["Anything else you'd like to know? 😊",
                             "Let me know if you'd like to order 😊"], turn)


def product_facts(p: Product, intents: set[str], lang: str, turn: int = 0) -> list[str]:
    """Only the facts that were asked, as a short friendly reply.

    One fact  -> one sentence ("Red Cotton Kurti এর দাম 1,250 টাকা।").
    Several   -> a title line and one fact per line.
    Then one follow-up question. If nothing specific was asked: price + sizes + stock.
    """
    asked = intents & {"price", "size", "color", "stock"}
    wanted = asked or {"price", "size", "stock"}
    bn = lang == "bn"
    sizes, colors = ", ".join(_split(p.sizes)), _colors(p, lang)
    if "size" in wanted and not sizes:
        wanted = wanted - {"size"} or {"price"}
    if "color" in wanted and not colors:
        wanted = wanted - {"color"} or {"price"}

    if len(wanted) == 1:
        (fact,) = wanted
        if fact == "price":
            line = f"{p.name} এর দাম: {p.price:,} টাকা 🛍️" if bn else \
                f"The {p.name} is {p.price:,} Taka 🛍️"
        elif fact == "size":
            line = f"{p.name} এর সাইজ: {sizes}" if bn else f"The {p.name} comes in sizes {sizes}."
        elif fact == "color":
            line = f"{p.name} এর কালার: {colors}" if bn else f"The {p.name} comes in {colors}."
        elif p.stock > 0:
            line = f"হ্যাঁ, {p.name} স্টকে আছে ✅" if bn else f"Yes, the {p.name} is in stock ✅"
        else:
            line = f"দুঃখিত, {p.name} এখন স্টকে নেই ❌" if bn else \
                f"Sorry, the {p.name} is out of stock right now ❌"
        return [line, _next_question(p, wanted, lang, turn)]

    lines = [f"{p.name} 🛍️"]
    if "price" in wanted:
        lines.append(f"দাম: {p.price:,} টাকা" if bn else f"Price: {p.price:,} Taka")
    if "size" in wanted:
        lines.append(f"সাইজ: {sizes}" if bn else f"Sizes: {sizes}")
    if "color" in wanted:
        lines.append(f"কালার: {colors}" if bn else f"Colors: {colors}")
    if "stock" in wanted:
        if p.stock > 0:
            lines.append("স্টকে আছে ✅" if bn else "In stock ✅")
        else:
            lines.append("এখন স্টকে নেই ❌" if bn else "Out of stock right now ❌")
    return lines + [_next_question(p, wanted, lang, turn)]


def size_answer(p: Product, asked: str, available: bool, lang: str) -> list[str]:
    """'L size ache?' -> a direct yes/no, and the other sizes when it's a no."""
    bn = lang == "bn"
    if available:
        return [f"হ্যাঁ, {p.name} এর {asked} সাইজ আছে ✅" if bn else
                f"Yes, the {p.name} is available in size {asked} ✅",
                "অর্ডার করতে চাইলে জানাবেন 😊" if bn else "Let me know if you'd like to order 😊"]
    sizes = ", ".join(_split(p.sizes))
    return [f"দুঃখিত, {p.name} এর {asked} সাইজ নেই।" if bn else
            f"Sorry, the {p.name} is not available in size {asked}.",
            f"যে সাইজগুলো আছে: {sizes}" if bn else f"Sizes we have: {sizes}",
            "এর মধ্যে কোনটা হবে?" if bn else "Would one of these work for you?"]


def color_answer(p: Product, color: str, available: bool, lang: str) -> list[str]:
    """'kalo ta ache?' about the last product -> a direct yes/no, and the colors we have."""
    bn = lang == "bn"
    shown = (to_bangla_word(color.lower()) or color) if bn else color.lower()
    if available:
        return [f"হ্যাঁ, {p.name} {shown} কালারে আছে ✅" if bn else
                f"Yes, the {p.name} is available in {shown} ✅",
                "কোন সাইজটা লাগবে?" if bn and p.sizes else
                ("Which size do you need?" if p.sizes else "Let me know if you'd like to order 😊")]
    return [f"দুঃখিত, {p.name} {shown} কালারে নেই।" if bn else
            f"Sorry, the {p.name} doesn't come in {shown}.",
            f"যে কালারগুলো আছে: {_colors(p, lang)}" if bn else f"Colors we have: {_colors(p, lang)}",
            "এর মধ্যে কোনটা পছন্দ হয়?" if bn else "Would one of these work for you?"]


def product_list(products: list[Product], lang: str, ask: bool = True) -> list[str]:
    head = "আমাদের কাছে আছে:" if lang == "bn" else "We have:"
    unit = "টাকা" if lang == "bn" else "Taka"
    lines = [head] + [f"{i}. {p.name} — {p.price:,} {unit}" for i, p in enumerate(products, 1)]
    if ask and len(products) > 1:
        lines.append("কোনটা পছন্দ হয়েছে? নম্বরটা লিখলেই বিস্তারিত জানাবো 😊" if lang == "bn" else
                     "Which one do you like? Just send the number for details 😊")
    return lines


def no_more_products(lang: str) -> str:
    return "এই মুহূর্তে এগুলোই আছে 😊 অন্য কোনো ধরনের কিছু খুঁজছেন?" if lang == "bn" else \
        "That's all we have in this range right now 😊 Looking for something else?"


def faq_answer(f: FAQ, lang: str) -> str:
    return f.answer_bn if lang == "bn" else f.answer_en


def offer_line(o: Offer, lang: str) -> str:
    """An offer added on its own, later in the chat (never pushy)."""
    return f"🎁 একটা অফারও চলছে: {o.details_bn}" if lang == "bn" else \
        f"🎁 By the way, we have an offer: {o.details_en}"


def offers_answer(offers: list[Offer], lang: str) -> list[str]:
    """The customer asked about offers: show every offer they haven't seen yet."""
    bn = lang == "bn"
    text = [o.details_bn if bn else o.details_en for o in offers]
    if len(offers) == 1:
        return [f"🎁 অফার: {text[0]}" if bn else f"🎁 Offer: {text[0]}"]
    head = "🎁 এখন আমাদের অফারগুলো:" if bn else "🎁 Our offers right now:"
    return [head] + [f"{i}. {t}" for i, t in enumerate(text, 1)]


def no_more_offers(total: int, lang: str) -> str:
    """Asked for another offer, but every offer was already shown."""
    if lang == "bn":
        if total == 1:
            return "এখন শুধু এই একটা অফারই চলছে 😊 নতুন অফার এলে জানাবো।"
        return f"এখন এই {total}টা অফারই চলছে 😊 নতুন অফার এলে জানাবো।"
    if total == 1:
        return "Right now that's our only offer 😊 I'll let you know when a new one comes."
    return f"Right now we have just these {total} offers 😊 I'll let you know when a new one comes."


def ask_what_more(lang: str) -> str:
    """A short follow-up ("ar?", "more") with nothing to continue: ask, don't hand over."""
    return "আর কী জানতে চান? দাম, সাইজ, ডেলিভারি বা অফার, যেকোনো কিছু জিজ্ঞেস করুন 😊" if lang == "bn" else \
        "What else would you like to know? Ask me about price, size, delivery or offers 😊"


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
    return "কোন প্রোডাক্টটার কথা বলছেন? নম্বর বা নামটা লিখে পাঠান 😊" if lang == "bn" else \
        "Which product do you mean? Send its number or name 😊"


def handover(lang: str) -> str:
    return "আপনার মেসেজটা আমাদের টিমের কাছে পাঠিয়েছি। একজন শীঘ্রই উত্তর দেবেন। 🙏" if lang == "bn" else \
        "I've passed your message to our team. Someone will reply soon. 🙏"


def join(lines: list[str]) -> str:
    return "\n".join(line for line in lines if line)


# Tap-to-ask buttons under a reply (Messenger "quick replies", max 20 characters each).
# A tap sends the button's text as a normal customer message, so the bot already
# understands each one.
_CHIPS = {
    "product": (["সাইজ", "কালার", "ডেলিভারি চার্জ"], ["Size", "Color", "Delivery charge"]),
    "start": (["কালেকশন দেখান", "ডেলিভারি চার্জ", "পেমেন্ট"], ["Show collection", "Delivery charge", "Payment"]),
}


def quick_replies(topic: str | None, lang: str) -> list[str]:
    bn, en = _CHIPS.get(topic or "", ([], []))
    return bn if lang == "bn" else en
