"""Set 6: whole chats (several messages each), written BEFORE tuning experiment 7.

Each turn: (customer message, expected outcome, expected reply language).
Outcomes are the same as evaluate.py, plus:
  "offers" = an offer answer (the offers, or "these are all the offers")
  "ask"    = the bot asks what else they want (not a handover)
Language: "bn" = reply in Bangla script, "en" = English. Never Banglish.
"""
P = "product:"
F = "faq:"
DELIVERY = F + "What is the delivery charge?"
DAYS = F + "How many days does delivery take?"
COD = F + "Do you have cash on delivery?"
PAY = F + "How can I pay?"
RETURN = F + "What is the return policy?"
ORDER = F + "How do I order?"
CHART = F + "Is the size chart available?"
PIC = F + "Is the colour same as the picture?"
CHECK = F + "Can I check the product before paying?"
PHONE = F + "What is your phone number?"
STITCH = F + "Are the dresses stitched or unstitched?"
SHOP = F + "Where is your shop?"

CHATS = [
    # 1. The screenshot chat
    [("hi", "small", "en"),
     ("how much three piece set Price?", "list", "en"),
     ("give some offer information", "offers", "en"),
     ("ar", "offers", "en"),
     ("another offer", "offers", "en"),
     ("only one offer?", "offers", "en")],
    # 2. Banglish shopper: list -> pick -> sizes -> delivery
    [("apu kurti dekhan", "list", "bn"),
     ("2 number ta koto?", P + "Blue Linen Kurti", "bn"),
     ("size ki ki ache", P + "Blue Linen Kurti", "bn"),
     ("dhakar baire delivery charge koto", DELIVERY, "bn"),
     ("ok thanks apu", "small", "bn")],
    # 3. English shopper, follow-ups without naming the product
    [("Do you have a jamdani saree?", P + "Jamdani Saree", "en"),
     ("what colors?", P + "Jamdani Saree", "en"),
     ("price?", P + "Jamdani Saree", "en"),
     ("can i pay with bkash", PAY, "en"),
     ("thank you", "small", "en")],
    # 4. Bangla script all the way
    [("আসসালামু আলাইকুম", "small", "bn"),
     ("হিজাবের দাম কত?", P + "Cotton Hijab", "bn"),
     ("কি কি কালার আছে?", P + "Cotton Hijab", "bn"),
     ("আর?", P + "Cotton Hijab", "bn"),
     ("ক্যাশ অন ডেলিভারি আছে?", COD, "bn")],
    # 5. "ar" right at the start / with nothing to continue
    [("ar", "ask", "bn"),
     ("borka ache?", P + "Black Abaya Borka", "bn"),
     ("56 size ache?", P + "Black Abaya Borka", "bn")],
    # 6. Out of stock and asking for something similar
    [("black georgette kurti ache?", P + "Black Georgette Kurti", "bn"),
     ("onno kurti dekhan", "list", "bn"),
     ("1 no ta", P + "Red Cotton Kurti", "bn")],
    # 7. Price-limit search then more
    [("1500 takar niche ki ache?", "list", "bn"),
     ("aro dekhan", "list", "bn")],
    # 8. English customer, short words keep English
    [("How much is the chiffon orna?", P + "Chiffon Orna", "en"),
     ("ok", "small", "en"),
     ("more", P + "Chiffon Orna", "en"),
     ("how long does delivery take", DAYS, "en")],
    # 9. Offers asked in Banglish, then again
    [("kono offer ache?", "offers", "bn"),
     ("ar kono offer nai?", "offers", "bn"),
     ("delivery charge koto", DELIVERY, "bn")],
    # 10. Sizes for a three-piece, then chart
    [("green three piece er dam koto", P + "Green Cotton Three-Piece", "bn"),
     ("XXL ache?", P + "Green Cotton Three-Piece", "bn"),
     ("size chart ta den", CHART, "bn")],
    # 11. Order flow questions (no ordering in v1, FAQ answers)
    [("katan silk saree koto", P + "Katan Silk Saree", "bn"),
     ("order korbo kivabe", ORDER, "bn"),
     ("advance dite hobe?", PAY, "bn")],
    # 12. Wants a human
    [("pink three piece dam koto", P + "Pink Three-Piece Set", "bn"),
     ("apnader sathe kotha bolte chai", "handover", "bn")],
    # 13. English: list then "the first one"
    [("show me your sarees", "list", "en"),
     ("the first one", P + "Jamdani Saree", "en"),
     ("is it in stock?", P + "Jamdani Saree", "en")],
    # 14. Mixed: English question after Banglish chat switches to English
    [("lal kurti ache?", P + "Red Cotton Kurti", "bn"),
     ("What is the return policy?", RETURN, "en")],
    # 15. Picture / quality / check
    [("hijab er real pic ache?", PIC, "bn"),
     ("parcel khule dekhe nite parbo?", CHECK, "bn"),
     ("thik ache", "small", "bn")],
    # 16. Stitched?
    [("three piece gula ki selai kora?", STITCH, "bn"),
     ("ar kurti?", STITCH, "bn")],
    # 17. "ar ki ache" after a single product
    [("orna koto", P + "Chiffon Orna", "bn"),
     ("ar ki ache?", P + "Chiffon Orna", "bn")],
    # 18. Number pick with Bangla digits
    [("শাড়ি দেখান", "list", "bn"),
     ("২ নম্বরটা", P + "Katan Silk Saree", "bn"),
     ("দাম কত?", P + "Katan Silk Saree", "bn")],
    # 19. English chat: "any other offer?"
    [("Do you have any offer?", "offers", "en"),
     ("any other offer?", "offers", "en"),
     ("ok thanks", "small", "en")],
    # 20. Phone and shop
    [("apnader phone number ta din", PHONE, "bn"),
     ("shop kothay?", SHOP, "bn")],
    # 21. Abaya, English, size check
    [("abaya price", P + "Black Abaya Borka", "en"),
     ("size 54 available?", P + "Black Abaya Borka", "en")],
    # 22. Casual
    [("hlw", "small", "bn"),
     ("vai blue kurti er dam koto", P + "Blue Linen Kurti", "bn"),
     ("hmm", "small", "bn"),
     ("aro kichu?", P + "Blue Linen Kurti", "bn")],
]
