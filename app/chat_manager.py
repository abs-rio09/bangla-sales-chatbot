"""Chat manager. Day 2 version: save the message and reply "Hello"."""
from sqlalchemy.orm import Session

from app.models import Conversation, Message, Seller


def get_conversation(db: Session, seller: Seller, psid: str) -> Conversation:
    """Find this customer's chat with this seller, or start a new one."""
    conv = db.query(Conversation).filter_by(seller_id=seller.id, customer_psid=psid).first()
    if conv is None:
        conv = Conversation(seller_id=seller.id, customer_psid=psid)
        db.add(conv)
        db.flush()  # gives conv.id
    return conv


def handle_message(db: Session, seller: Seller, psid: str, text: str) -> str | None:
    conv = get_conversation(db, seller, psid)
    db.add(Message(seller_id=seller.id, conversation_id=conv.id, sender="customer", text=text))
    reply = "Hello! 👋"
    db.add(Message(seller_id=seller.id, conversation_id=conv.id, sender="bot", text=reply))
    db.commit()
    return reply
