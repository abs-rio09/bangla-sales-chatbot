"""FAQ library: questions customers of Bangladeshi clothing pages often ask.

Built from common question TYPES seen on public F-commerce FAQ pages and news
about online shopping in Bangladesh. The wording is our own (no seller's text
copied, no customer data).

Each topic has:
  question   short English question (shown in the dashboard)
  answer_bn  Bangla answer TEMPLATE: fill every [ ... ] with your shop's facts
  answer_en  English answer TEMPLATE
  keywords   many ways customers ask it: Banglish, Bangla, English, typos

The answers are only templates. scripts/faq_library.py never adds a topic
whose answer still has a [ ... ] blank, so the bot can't send made-up facts.
"""

LIBRARY: list[dict] = [
    {
        "question": "What is the delivery charge?",
        "answer_bn": "ডেলিভারি চার্জ:\nঢাকার ভিতরে: [ ] টাকা\nঢাকার বাইরে: [ ] টাকা",
        "answer_en": "Delivery charge:\nInside Dhaka: [ ] Taka\nOutside Dhaka: [ ] Taka",
        "keywords": "delivery charge koto, delivery khoroch, delivary charge, deliveri charge, charge koto, "
                    "dhakar baire charge, dhakar vitore charge, outside dhaka charge, inside dhaka charge, "
                    "shipping charge, shipping fee, shipping cost, delivery fee, courier charge, "
                    "home delivery, ডেলিভারি চার্জ কত, শিপিং চার্জ, ঢাকার বাইরে চার্জ, ঢাকার ভিতরে চার্জ, "
                    "কুরিয়ার চার্জ, হোম ডেলিভারি",
    },
    {
        "question": "How many days does delivery take?",
        "answer_bn": "ডেলিভারি সময়:\nঢাকার ভিতরে: [ ] দিন\nঢাকার বাইরে: [ ] দিন",
        "answer_en": "Delivery time:\nInside Dhaka: [ ] days\nOutside Dhaka: [ ] days",
        "keywords": "kobe pabo, kalke pabo, ajke pabo, koto din lagbe, kotodin, koydin, koy din, hate pabo, kobe pouchabe, "
                    "delivery time, how many days, how long, when will i get, koto somoy lage, "
                    "কবে পাবো, কত দিন লাগবে, কয়দিন, কত সময় লাগে, হাতে পাবো, কবে পৌঁছাবে",
    },
    {
        "question": "Do you have cash on delivery?",
        "answer_bn": "[জি, ক্যাশ অন ডেলিভারি আছে।] প্রোডাক্ট হাতে পেয়ে টাকা দিবেন।",
        "answer_en": "[Yes, we have cash on delivery.] Pay when you get the product.",
        "keywords": "cash on delivery, cash on delivary, cod, hate peye taka, hate pawar por taka, "
                    "pore taka dibo, ক্যাশ অন ডেলিভারি, হাতে পেয়ে টাকা",
    },
    {
        "question": "How can I pay?",
        "answer_bn": "পেমেন্ট: [বিকাশ / নগদ / ক্যাশ অন ডেলিভারি]।\nঅ্যাডভান্স: [ ]",
        "answer_en": "Payment: [bKash / Nagad / cash on delivery].\nAdvance: [ ]",
        "keywords": "payment, payment option, payment method, bkash, bikash, nagad, rocket, advance, "
                    "advance koto, ogrim, kivabe taka dibo, pay, অগ্রিম, বিকাশ, নগদ, রকেট, পেমেন্ট, অ্যাডভান্স",
    },
    {
        "question": "What is the return policy?",
        "answer_bn": "রিটার্ন/এক্সচেঞ্জ: [ ] দিনের মধ্যে [ ]।",
        "answer_en": "Return/exchange: within [ ] days, [ ].",
        "keywords": "return, return policy, exchange, exchange policy, ferot, bodlano, bodle, change kora jabe, "
                    "size na mille, size choto hole, pochondo na hole, fit na hole, "
                    "রিটার্ন, ফেরত, বদলানো, এক্সচেঞ্জ, পছন্দ না হলে",
    },
    {
        "question": "Where is your shop?",
        "answer_bn": "[আমাদের কোনো ফিজিক্যাল শপ নেই। শুধু অনলাইনে অর্ডার নেওয়া হয়।]",
        "answer_en": "[We have no physical shop. We sell online only.]",
        "keywords": "shop kothay, dokan, address, thikana, location, outlet, showroom, "
                    "দোকান কোথায়, ঠিকানা, আউটলেট, শোরুম",
    },
    {
        "question": "How do I order?",
        "answer_bn": "অর্ডার করতে নাম, ঠিকানা, ফোন নম্বর আর প্রোডাক্টের নাম পাঠান।",
        "answer_en": "To order, send your name, address, phone number and the product name.",
        "keywords": "order korbo kivabe, order kivabe, order korar niyom, how to order, how to buy, how do i buy, "
                    "kivabe kinbo, place an order, "
                    "order dite chai, কিভাবে অর্ডার করবো, অর্ডার কিভাবে দিবো",
    },
    {
        "question": "What are your opening hours?",
        "answer_bn": "আমরা [প্রতিদিন সকাল __টা থেকে রাত __টা] পর্যন্ত উত্তর দিই।",
        "answer_en": "We reply [every day from __ AM to __ PM].",
        "keywords": "kokhon khola, time, opening hours, what time open, koyta porjonto, reply den, "
                    "কখন খোলা, সময়, কয়টা পর্যন্ত",
    },
    {
        "question": "Is the size chart available?",
        "answer_bn": "সাইজ চার্ট (বুক মাপ):\n[S: __  M: __  L: __  XL: __]",
        "answer_en": "Size chart (chest):\n[S: __  M: __  L: __  XL: __]",
        "keywords": "size chart, size guide, map, measurement, maper chart, bodyr map, "
                    "সাইজ চার্ট, মাপ, মাপের চার্ট",
    },
    {
        "question": "Is the colour same as the picture?",
        "answer_bn": "[জি, ছবির মতোই।] লাইটের কারণে কালার সামান্য আলাদা লাগতে পারে।",
        "answer_en": "[Yes, same as the picture.] Light can make the colour look a little different.",
        "keywords": "chobir moto, chobir sathe mil, pic er moto, same color, same as picture, real pic, "
                    "ছবির মতো, ছবির সাথে মিল",
    },
    # ----- extra topics (common on BD pages) -----
    {
        "question": "Can I check the product before paying?",
        "answer_bn": "[জি, ডেলিভারি ম্যানের সামনে পার্সেল খুলে দেখে নিতে পারবেন।]",
        "answer_en": "[Yes, you can open the parcel and check it in front of the delivery man.]",
        "keywords": "khule dekhe, parcel khule, check kore, dekhe nite, check korbo, check before paying, "
                    "check before pay, open the parcel, খুলে দেখে, পার্সেল খুলে, চেক করা, দেখে নিতে",
    },
    {
        "question": "Is the quality good?",
        "answer_bn": "[কাপড়ের মান ও ধরন এখানে লিখুন।]",
        "answer_en": "[Write your fabric and quality details here.]",
        "keywords": "quality, kaporer quality, kapor kemon, maan kemon, fabric quality, good quality, "
                    "কোয়ালিটি, কাপড়ের মান, কাপড় কেমন",
    },
    {
        "question": "What is your phone number?",
        "answer_bn": "ফোন/হোয়াটসঅ্যাপ: [ ]",
        "answer_en": "Phone/WhatsApp: [ ]",
        "keywords": "phone number, mobile number, contact number, whatsapp number, imo, contact, "
                    "ফোন নাম্বার, মোবাইল নাম্বার, হোয়াটসঅ্যাপ, যোগাযোগ",
    },
    {
        "question": "Do you deliver outside Bangladesh?",
        "answer_bn": "[দুঃখিত, এখন শুধু বাংলাদেশের ভিতরে ডেলিভারি দিই।]",
        "answer_en": "[Sorry, we deliver only inside Bangladesh for now.]",
        "keywords": "bidesh, bideshe, desher baire, outside bangladesh, abroad, international, ship to, "
                    "বিদেশ, দেশের বাইরে",
    },
    {
        "question": "Are the dresses stitched or unstitched?",
        "answer_bn": "[কোনগুলো সেলাই করা (রেডিমেড) আর কোনগুলো আনস্টিচ, এখানে লিখুন।]",
        "answer_en": "[Write which dresses are stitched (ready-made) and which are unstitched.]",
        "keywords": "stitched, unstitched, selai, selai kora, readymade, ready made, "
                    "সেলাই করা, আনস্টিচ, রেডিমেড",
    },
]


def has_blanks(text: str) -> bool:
    """True while the seller has not filled a template ([ ... ] or __ left)."""
    return "[" in text or "__" in text
