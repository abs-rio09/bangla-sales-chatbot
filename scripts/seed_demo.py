"""Add a DEMO seller with sample products, FAQs and offers (for testing).

These are SAMPLE data, not your real shop. Replace them with your real
products and FAQs in the dashboard (Day 6).

Run:  python -m scripts.seed_demo
Login after: email demo@shop.local  password demo1234
"""
from app import models  # noqa: F401
from app.db import SessionLocal
from app.indexing import reindex_seller
from app.faq_library import LIBRARY
from app.models import FAQ, Offer, Product, Seller
from app.security import hash_password
from scripts.faq_library import merge_keywords

DEMO_EMAIL = "demo@shop.local"

PRODUCTS = [
    # name, category, price, sizes, colors, stock, keywords
    ("Red Cotton Kurti", "kurti", 1250, "S,M,L,XL", "Red,Maroon", 12, "lal kurti, cotton kurti, লাল কুর্তি"),
    ("Blue Linen Kurti", "kurti", 1450, "M,L,XL", "Blue,White", 5, "nil kurti, linen kurti, নীল কুর্তি"),
    ("Black Georgette Kurti", "kurti", 1650, "S,M,L", "Black", 0, "kalo kurti, georgette, কালো কুর্তি"),
    ("Pink Three-Piece Set", "three-piece", 2350, "M,L,XL,XXL", "Pink,Peach", 8, "3 piece, threepiece, golapi, থ্রি পিস, গোলাপি"),
    ("Green Cotton Three-Piece", "three-piece", 1950, "M,L,XL", "Green", 6, "sobuj 3 piece, threepiece, থ্রি পিস"),
    ("Jamdani Saree", "saree", 4500, "Free Size", "White,Red", 3, "jamdani, shari, sari, শাড়ি, জামদানি"),
    ("Katan Silk Saree", "saree", 5200, "Free Size", "Maroon,Golden", 2, "katan, silk saree, কাতান শাড়ি"),
    ("Black Abaya Borka", "borka", 2800, "52,54,56,58", "Black", 10, "borka, borkha, abaya, বোরকা"),
    ("Cotton Hijab", "hijab", 350, "Free Size", "Black,White,Pink,Blue", 40, "hijab, হিজাব"),
    ("Chiffon Orna", "orna", 450, "Free Size", "Red,Black,White", 25, "orna, urna, dupatta, ওড়না"),
]

FAQS = [
    # question, answer_bn, answer_en, keywords
    ("What is the delivery charge?",
     "ডেলিভারি চার্জ:\nঢাকার ভিতরে: 60 টাকা\nঢাকার বাইরে: 120 টাকা",
     "Delivery charge:\nInside Dhaka: 60 Taka\nOutside Dhaka: 120 Taka",
     "delivery charge koto, ডেলিভারি চার্জ কত, delivery fee, shipping cost, dhakar baire charge"),
    ("How many days does delivery take?",
     "ডেলিভারি সময়:\nঢাকার ভিতরে: 1-2 দিন\nঢাকার বাইরে: 3-5 দিন",
     "Delivery time:\nInside Dhaka: 1-2 days\nOutside Dhaka: 3-5 days",
     "kobe pabo, koto din lagbe, কবে পাবো, কত দিন লাগবে, delivery time, how many days"),
    ("Do you have cash on delivery?",
     "জি, ক্যাশ অন ডেলিভারি আছে। প্রোডাক্ট হাতে পেয়ে টাকা দিবেন।",
     "Yes, we have cash on delivery. Pay when you get the product.",
     "cash on delivery, cod, ক্যাশ অন ডেলিভারি, hate peye taka"),
    ("How can I pay?",
     "পেমেন্ট: বিকাশ, নগদ অথবা ক্যাশ অন ডেলিভারি।",
     "Payment: bKash, Nagad or cash on delivery.",
     "payment, bkash, nagad, বিকাশ, নগদ, পেমেন্ট, kivabe taka dibo"),
    ("What is the return policy?",
     "রিটার্ন: প্রোডাক্ট পাওয়ার 3 দিনের মধ্যে বদলানো যাবে (ট্যাগ থাকতে হবে)।",
     "Return: you can exchange within 3 days of delivery (tag must be on).",
     "return, exchange, ferot, bodlano, রিটার্ন, ফেরত, বদলানো, change kora jabe"),
    ("Where is your shop?",
     "আমাদের কোনো ফিজিক্যাল শপ নেই। শুধু অনলাইনে অর্ডার নেওয়া হয়।",
     "We have no physical shop. We sell online only.",
     "shop kothay, address, dokan, দোকান কোথায়, ঠিকানা, location"),
    ("How do I order?",
     "অর্ডার করতে নাম, ঠিকানা, ফোন নম্বর আর প্রোডাক্টের নাম পাঠান।",
     "To order, send your name, address, phone number and the product name.",
     "order korbo kivabe, কিভাবে অর্ডার করবো, how to order, order dite chai"),
    ("What are your opening hours?",
     "আমরা প্রতিদিন সকাল 10টা থেকে রাত 10টা পর্যন্ত উত্তর দিই।",
     "We reply every day from 10 AM to 10 PM.",
     "kokhon khola, time, opening hours, কখন খোলা, সময়"),
    ("Is the size chart available?",
     "সাইজ চার্ট (বুক মাপ):\nS: 34\nM: 36\nL: 38\nXL: 40\nXXL: 42",
     "Size chart (chest):\nS: 34\nM: 36\nL: 38\nXL: 40\nXXL: 42",
     "size chart, map, measurement, সাইজ চার্ট, মাপ, bodyr map"),
    ("Is the colour same as the picture?",
     "জি, ছবির মতোই কালার। লাইটের কারণে সামান্য পার্থক্য হতে পারে।",
     "Yes, the colour is the same as the picture. Light can make a small difference.",
     "chobir moto, same color, ছবির মতো, real pic, original"),
    # extra topics from app/faq_library.py (sample answers)
    ("Can I check the product before paying?",
     "জি, ডেলিভারি ম্যানের সামনে পার্সেল খুলে দেখে নিতে পারবেন।",
     "Yes, you can open the parcel and check it in front of the delivery man.", ""),
    ("Is the quality good?",
     "সব কাপড় আরামদায়ক কটন ও লিনেন, ধোয়ার পর রং যায় না।",
     "Our fabrics are soft cotton and linen; the colour does not fade after washing.", ""),
    ("What is your phone number?",
     "ফোন/হোয়াটসঅ্যাপ: 01XXXXXXXXX (নমুনা)",
     "Phone/WhatsApp: 01XXXXXXXXX (sample)", ""),
    ("Do you deliver outside Bangladesh?",
     "দুঃখিত, এখন শুধু বাংলাদেশের ভিতরে ডেলিভারি দিই।",
     "Sorry, we deliver only inside Bangladesh for now.", ""),
    ("Are the dresses stitched or unstitched?",
     "কুর্তি ও বোরকা সেলাই করা (রেডিমেড)। থ্রি-পিস আনস্টিচ।",
     "Kurtis and borkas are stitched (ready-made). Three-pieces are unstitched.", ""),
]

OFFERS = [
    # title, details_bn, details_en, product name (None = whole shop)
    ("Free delivery", "2000 টাকার বেশি অর্ডারে ঢাকার ভিতরে ফ্রি ডেলিভারি!",
     "Free delivery inside Dhaka on orders over 2000 Taka!", None),
    ("Kurti combo", "যেকোনো 2টা কুর্তি একসাথে নিলে 200 টাকা ছাড়!",
     "Buy any 2 kurtis together and get 200 Taka off!", "Red Cotton Kurti"),
]


def main() -> None:
    with SessionLocal() as db:
        old = db.query(Seller).filter_by(email=DEMO_EMAIL).first()
        if old:
            db.delete(old)  # remove old demo data (cascade deletes its rows)
            db.commit()

        seller = Seller(name="Demo Clothing (sample)", email=DEMO_EMAIL,
                        password_hash=hash_password("demo1234"), fb_page_id="demo-page")
        db.add(seller)
        db.flush()

        by_name = {}
        for name, cat, price, sizes, colors, stock, kw in PRODUCTS:
            p = Product(seller_id=seller.id, name=name, category=cat, price=price,
                        sizes=sizes, colors=colors, stock=stock, keywords=kw)
            db.add(p)
            by_name[name] = p
        library_kw = {t["question"]: t["keywords"] for t in LIBRARY}
        for q, bn, en, kw in FAQS:
            kw = merge_keywords(kw, library_kw.get(q, ""))
            db.add(FAQ(seller_id=seller.id, question=q, answer_bn=bn, answer_en=en, keywords=kw))
        db.flush()
        for title, bn, en, pname in OFFERS:
            db.add(Offer(seller_id=seller.id, title=title, details_bn=bn, details_en=en,
                         product_id=by_name[pname].id if pname else None))
        db.commit()

        n_products, n_faqs = reindex_seller(db, seller.id)
        print(f"Demo seller id={seller.id}: {n_products} products, {n_faqs} FAQs, {len(OFFERS)} offers")
        print("Dashboard login: demo@shop.local / demo1234")


if __name__ == "__main__":
    main()
