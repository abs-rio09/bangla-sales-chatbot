"""Fourth held-out set (written 2026-12-06 BEFORE the FAQ-library change, experiment 5).

Built from common question TYPES that customers send to Bangladeshi clothing
pages (public FAQ pages, news articles about F-commerce). Wording is our own;
no real customer messages or personal data. Messy spelling on purpose.

Five topics here are NEW for the demo shop (it gets them from the FAQ library):
  check before paying, quality, phone number, outside Bangladesh, stitched/unstitched.
"""

DC = "faq:What is the delivery charge?"
DT = "faq:How many days does delivery take?"
COD = "faq:Do you have cash on delivery?"
PAY = "faq:How can I pay?"
RET = "faq:What is the return policy?"
SHOP = "faq:Where is your shop?"
ORDER = "faq:How do I order?"
HOURS = "faq:What are your opening hours?"
SIZE = "faq:Is the size chart available?"
PIC = "faq:Is the colour same as the picture?"
CHECK = "faq:Can I check the product before paying?"
QUALITY = "faq:Is the quality good?"
PHONE = "faq:What is your phone number?"
ABROAD = "faq:Do you deliver outside Bangladesh?"
STITCH = "faq:Are the dresses stitched or unstitched?"

CASES = [
    # --- delivery charge ---
    ("delivary charge koto?", DC),
    ("dhakar vitore charge koto", DC),
    ("outside dhaka delivery charge?", DC),
    ("ঢাকার বাইরে চার্জ কত নিবেন", DC),
    ("khulna te delivery charge kmn", DC),
    ("2 ta nile delivery charge ki ekoi?", DC),
    ("শিপিং চার্জ কত?", DC),
    ("what's the shipping fee", DC),
    ("charge koto pore delivery te", DC),
    # --- delivery time ---
    ("kotodin lagbe delivery hote", DT),
    ("koy din e hate pabo", DT),
    ("barishal e kobe pouchabe", DT),
    ("ডেলিভারি হতে কত সময় লাগে?", DT),
    ("when will i get it", DT),
    ("delivery time koto din?", DT),
    ("ajke order korle kalke pabo?", DT),
    # --- COD ---
    ("cash on delivary ache?", COD),
    ("ক্যাশ অন ডেলিভারি হবে?", COD),
    ("product hate pawar por taka dibo", COD),
    ("do you have cod", COD),
    # --- payment ---
    ("bkash e payment kora jabe?", PAY),
    ("bikash naki nagad?", PAY),
    ("payment option ki ki", PAY),
    ("বিকাশ নাম্বার দিন", PAY),
    ("advance koto dite hobe", PAY),
    ("can i pay by nagad", PAY),
    # --- return / exchange ---
    ("size choto hole change kore diben?", RET),
    ("পণ্য পছন্দ না হলে ফেরত দেয়া যাবে?", RET),
    ("exchange er niyom ki", RET),
    ("what is your exchange policy", RET),
    ("vul size asle bodle diben?", RET),
    # --- shop / order / hours ---
    ("apnader outlet ache?", SHOP),
    ("showroom kothay apnader", SHOP),
    ("আপনাদের ঠিকানা কি?", SHOP),
    ("order korar niyom ki", ORDER),
    ("ami order korte chai kivabe korbo", ORDER),
    ("how can i place an order", ORDER),
    ("অর্ডার কিভাবে দিবো?", ORDER),
    ("apnara koyta porjonto reply den", HOURS),
    ("what time are you open", HOURS),
    # --- size chart / picture ---
    ("size chart dewa jabe?", SIZE),
    ("মাপের চার্ট দিন", SIZE),
    ("do you have a size guide", SIZE),
    ("chobir sathe mil thakbe?", PIC),
    ("pic er moto same product dibe to?", PIC),
    ("ছবির মত কালার হবে তো?", PIC),
    # --- NEW topics ---
    ("parcel khule dekhe taka dite parbo?", CHECK),
    ("product dekhe nite parbo?", CHECK),
    ("পার্সেল খুলে চেক করা যাবে?", CHECK),
    ("can i check before paying", CHECK),
    ("delivery man er samne check korbo", CHECK),
    ("kaporer quality kemon?", QUALITY),
    ("quality valo to?", QUALITY),
    ("কাপড়ের মান কেমন?", QUALITY),
    ("is the fabric good quality", QUALITY),
    ("apnader phone number ta din", PHONE),
    ("contact number koto?", PHONE),
    ("আপনাদের মোবাইল নাম্বার দিন", PHONE),
    ("whatsapp number?", PHONE),
    ("bidesh e pathan?", ABROAD),
    ("do you ship to dubai", ABROAD),
    ("দেশের বাইরে ডেলিভারি দেন?", ABROAD),
    ("uk te delivery hobe?", ABROAD),
    ("three piece ki stitched na unstitched?", STITCH),
    ("jama ki selai kora?", STITCH),
    ("সেলাই করা নাকি আনস্টিচ?", STITCH),
    ("readymade dress?", STITCH),
    # --- products (must not break) ---
    ("lal kurti ta koto", "product:Red Cotton Kurti"),
    ("jamdani shari er dam", "product:Jamdani Saree"),
    ("hijab available?", "product:Cotton Hijab"),
    ("borka 56 size hobe?", "product:Black Abaya Borka"),
    ("চিফন ওড়নার দাম?", "product:Chiffon Orna"),
    ("katan saree colour ki ki", "product:Katan Silk Saree"),
    # --- lists ---
    ("kurti collection dekhan", "list"),
    ("1000 takar niche ki ache", "list"),
    # --- hand over ---
    ("order cancel korte chai", "handover"),
    ("amar parcel ekhono ashe nai", "handover"),
    ("bhul product pathiyechen", "handover"),
    ("apnader sathe call e kotha bolte chai", "handover"),
    ("100 pcs paikari nibo", "handover"),
    ("tracking number din", "handover"),
    # --- small talk ---
    ("assalamualaikum", "small"),
    ("ok apu thanks", "small"),
    ("hlw", "small"),
]
