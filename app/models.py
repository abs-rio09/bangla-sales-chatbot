"""Database tables.

Multi-tenant rule: every table has seller_id, so one seller never sees
another seller's data. Always filter queries by seller_id.
"""
from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    BigInteger, Boolean, DateTime, Float, ForeignKey, Integer, String, Text,
    UniqueConstraint, func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app import crypto
from app.db import Base

TEXT_DIM = 384   # multilingual sentence-transformer size (used on Day 4)
IMAGE_DIM = 512  # CLIP image size (used after Day 7)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Seller(TimestampMixin, Base):
    """One business (one Facebook page) = one tenant."""
    __tablename__ = "sellers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    fb_page_id: Mapped[str | None] = mapped_column(String(64), unique=True)
    # Page access token, stored ENCRYPTED in the "page_access_token" column.
    # Use seller.page_access_token as normal: it encrypts/decrypts by itself.
    _page_token: Mapped[str | None] = mapped_column("page_access_token", Text)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str | None] = mapped_column(String(255))  # dashboard login (Day 6)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # --- seller's own bot settings (dashboard > Settings) ---
    bot_enabled: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    offer_after: Mapped[int | None] = mapped_column(Integer)        # None = app default
    auto_return_hours: Mapped[int] = mapped_column(Integer, default=0, server_default="0")  # 0 = never

    @property
    def page_access_token(self) -> str | None:
        return crypto.decrypt(self._page_token)

    @page_access_token.setter
    def page_access_token(self, value: str | None) -> None:
        self._page_token = crypto.encrypt(value)


class Product(TimestampMixin, Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    seller_id: Mapped[int] = mapped_column(ForeignKey("sellers.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(255))
    category: Mapped[str | None] = mapped_column(String(100))   # e.g. "kurti", "three-piece"
    description: Mapped[str | None] = mapped_column(Text)
    price: Mapped[int] = mapped_column(Integer)                  # in Taka, whole number
    sizes: Mapped[str | None] = mapped_column(String(100))      # e.g. "S,M,L,XL"
    colors: Mapped[str | None] = mapped_column(String(200))     # e.g. "Red,Blue"
    # Other names customers use, comma separated, e.g. "kurti, কুর্তি, lal kurti"
    keywords: Mapped[str | None] = mapped_column(Text)
    stock: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    embedding = mapped_column(Vector(TEXT_DIM), nullable=True)  # filled on Day 4


class ProductImage(TimestampMixin, Base):
    __tablename__ = "product_images"

    id: Mapped[int] = mapped_column(primary_key=True)
    seller_id: Mapped[int] = mapped_column(ForeignKey("sellers.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True)
    image_url: Mapped[str] = mapped_column(Text)
    embedding = mapped_column(Vector(IMAGE_DIM), nullable=True)  # CLIP, after Day 7


class FAQ(TimestampMixin, Base):
    """Fixed answers: delivery charge, return policy, payment, etc."""
    __tablename__ = "faqs"

    id: Mapped[int] = mapped_column(primary_key=True)
    seller_id: Mapped[int] = mapped_column(ForeignKey("sellers.id", ondelete="CASCADE"), index=True)
    question: Mapped[str] = mapped_column(Text)
    answer_bn: Mapped[str] = mapped_column(Text)   # Bangla answer
    answer_en: Mapped[str] = mapped_column(Text)   # English answer
    # Other ways customers ask this, comma separated, e.g. "delivery charge koto, ডেলিভারি চার্জ"
    keywords: Mapped[str | None] = mapped_column(Text)
    embedding = mapped_column(Vector(TEXT_DIM), nullable=True)


class Offer(TimestampMixin, Base):
    __tablename__ = "offers"

    id: Mapped[int] = mapped_column(primary_key=True)
    seller_id: Mapped[int] = mapped_column(ForeignKey("sellers.id", ondelete="CASCADE"), index=True)
    # NULL = whole shop. CASCADE: deleting a product deletes its own offers
    # (SET NULL would silently turn them into shop-wide offers).
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(255))
    details_bn: Mapped[str] = mapped_column(Text)
    details_en: Mapped[str] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Conversation(TimestampMixin, Base):
    """One chat between one customer and one seller's page."""
    __tablename__ = "conversations"
    __table_args__ = (UniqueConstraint("seller_id", "customer_psid"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    seller_id: Mapped[int] = mapped_column(ForeignKey("sellers.id", ondelete="CASCADE"), index=True)
    customer_psid: Mapped[str] = mapped_column(String(64))  # Messenger page-scoped user ID
    status: Mapped[str] = mapped_column(String(20), default="bot")  # "bot" or "human" (handover)
    last_product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id", ondelete="SET NULL"))  # follow-up memory
    questions_answered: Mapped[int] = mapped_column(Integer, default=0)  # for "offer later" rule
    offer_shown: Mapped[bool] = mapped_column(Boolean, default=False)
    # Conversation memory, so short follow-ups ("ar?", "another offer", "2 number ta") work
    last_topic: Mapped[str | None] = mapped_column(String(20))       # "product", "list", "offer", "faq"
    last_list_ids: Mapped[str | None] = mapped_column(String(200))   # products in the last list, "3,7,9"
    shown_offer_ids: Mapped[str | None] = mapped_column(String(200))  # offers already shown, "1,2"
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Message(TimestampMixin, Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    seller_id: Mapped[int] = mapped_column(ForeignKey("sellers.id", ondelete="CASCADE"), index=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"), index=True)
    sender: Mapped[str] = mapped_column(String(10))        # "customer", "bot" or "seller"
    text: Mapped[str | None] = mapped_column(Text)
    language: Mapped[str | None] = mapped_column(String(10))  # "bn", "en", "banglish" (Day 3)
    confidence: Mapped[float | None] = mapped_column(Float)   # match score (Day 4)
    # True on a bot message that handed the chat to the seller (shown as "unanswered")
    needs_human: Mapped[bool] = mapped_column(Boolean, default=False)
