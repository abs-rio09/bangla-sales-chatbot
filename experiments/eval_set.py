"""Held-out evaluation set (NOT used by the unit tests, not tuned on while writing).

Each case: (customer message, expected outcome)
Expected outcome:
  "product:<name>"  the reply must be about this product
  "faq:<question>"  the reply must contain this FAQ's answer
  "list"            a product list / "which one?" is the right reply
  "handover"        the bot should hand over (unknown question)
  "small"           greeting / thanks
Messy spelling on purpose: real customers type fast.
"""

CASES = [
    # --- product questions, Banglish, messy spelling ---
    ("lal kurtir dam kot?", "product:Red Cotton Kurti"),
    ("red kurtee price plz", "product:Red Cotton Kurti"),
    ("cotton kurti ta koto", "product:Red Cotton Kurti"),
    ("linen kurti ase?", "product:Blue Linen Kurti"),
    ("nil kurti XL hobe?", "product:Blue Linen Kurti"),
    ("georgette ta stock e ase?", "product:Black Georgette Kurti"),
    ("golapi three piece er price", "product:Pink Three-Piece Set"),
    ("pink 3pc koto", "product:Pink Three-Piece Set"),
    ("sobuj threepiece ta dekhan", "product:Green Cotton Three-Piece"),
    ("jamdani sharee koto", "product:Jamdani Saree"),
    ("jamdni saree dam", "product:Jamdani Saree"),
    ("katan sari ta koto pore", "product:Katan Silk Saree"),
    ("silk shari available?", "product:Katan Silk Saree"),
    ("abaya er size ki ki", "product:Black Abaya Borka"),
    ("borkha 54 size ache?", "product:Black Abaya Borka"),
    ("hijab ta koto kore", "product:Cotton Hijab"),
    ("hijab e ki ki color ase", "product:Cotton Hijab"),
    ("orna price", "product:Chiffon Orna"),
    ("chiffon orna lal ache?", "product:Chiffon Orna"),
    ("dupatta koto", "product:Chiffon Orna"),
    # --- product questions, Bangla ---
    ("লাল কুর্তিটা কত টাকা?", "product:Red Cotton Kurti"),
    ("নীল কুর্তির সাইজ কি কি?", "product:Blue Linen Kurti"),
    ("গোলাপি থ্রি পিসটার দাম কত", "product:Pink Three-Piece Set"),
    ("জামদানি শাড়ি আছে?", "product:Jamdani Saree"),
    ("বোরকার দাম কত?", "product:Black Abaya Borka"),
    ("হিজাবের কালার কি কি?", "product:Cotton Hijab"),
    ("কাতান শাড়ির দাম জানাবেন", "product:Katan Silk Saree"),
    # --- product questions, English ---
    ("price of the linen kurti?", "product:Blue Linen Kurti"),
    ("is the georgette kurti in stock", "product:Black Georgette Kurti"),
    ("how much for the green three piece", "product:Green Cotton Three-Piece"),
    ("what colors does the hijab come in", "product:Cotton Hijab"),
    ("do you have the abaya in size 56", "product:Black Abaya Borka"),
    ("jamdani saree price please", "product:Jamdani Saree"),
    # --- generic: should list or ask which ---
    ("kurti gula dekhan", "list"),
    ("sharee collection dekhan", "list"),
    ("three piece ki ki ache", "list"),
    ("show me your sarees", "list"),
    ("1500 takar moddhe kurti ache?", "list"),
    ("৫০০ টাকার নিচে কি আছে", "list"),
    # --- FAQs, varied wording ---
    ("dhakar baire delivery koto nen?", "faq:What is the delivery charge?"),
    ("shipping charge koto", "faq:What is the delivery charge?"),
    ("ঢাকার ভিতরে ডেলিভারি কত?", "faq:What is the delivery charge?"),
    ("delivery fee inside dhaka?", "faq:What is the delivery charge?"),
    ("koydin lagbe pete", "faq:How many days does delivery take?"),
    ("product pete koto din lage?", "faq:How many days does delivery take?"),
    ("how long does delivery take", "faq:How many days does delivery take?"),
    ("কয় দিনে পাবো?", "faq:How many days does delivery take?"),
    ("hate peye taka dewa jabe?", "faq:Do you have cash on delivery?"),
    ("COD ase?", "faq:Do you have cash on delivery?"),
    ("nagad e pay kora jay?", "faq:How can I pay?"),
    ("payment kivabe korbo", "faq:How can I pay?"),
    ("can i pay with bkash", "faq:How can I pay?"),
    ("product pochondo na hole ferot dewa jabe?", "faq:What is the return policy?"),
    ("exchange korte parbo?", "faq:What is the return policy?"),
    ("can i return it", "faq:What is the return policy?"),
    ("apnader shop kothay?", "faq:Where is your shop?"),
    ("দোকান কোথায়?", "faq:Where is your shop?"),
    ("order dibo kivabe?", "faq:How do I order?"),
    ("কিভাবে অর্ডার করবো", "faq:How do I order?"),
    ("kokhon reply den?", "faq:What are your opening hours?"),
    ("size chart ta den", "faq:Is the size chart available?"),
    ("body measurement chart?", "faq:Is the size chart available?"),
    ("chobir moto color pabo to?", "faq:Is the colour same as the picture?"),
    ("real pic er moto hobe?", "faq:Is the colour same as the picture?"),
    # --- should hand over ---
    ("amar order ta koi?", "handover"),
    ("ami gotokal order korechilam ekhono paini", "handover"),
    ("wholesale e nibo 50 pcs", "handover"),
    ("custom size e banano jabe?", "handover"),
    ("আমার পার্সেল এখনো আসেনি", "handover"),
    ("my parcel is damaged", "handover"),
    ("manusher sathe kotha bolbo", "handover"),
    # --- small talk ---
    ("salam", "small"),
    ("hello apu", "small"),
    ("ধন্যবাদ", "small"),
    ("thank you so much", "small"),
]
