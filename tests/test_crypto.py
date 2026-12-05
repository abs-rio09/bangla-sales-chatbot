"""Page tokens are stored encrypted when TOKEN_KEY is set."""
import uuid

from cryptography.fernet import Fernet
from sqlalchemy import text

from app.config import settings
from app.db import SessionLocal
from app.models import Seller


def test_token_encrypted_in_database(monkeypatch):
    monkeypatch.setattr(settings, "token_key", Fernet.generate_key().decode())
    with SessionLocal() as db:
        s = Seller(name="Enc", email=f"{uuid.uuid4().hex[:8]}@x.local", page_access_token="EAAG-secret")
        db.add(s)
        db.commit()
        raw = db.execute(text("SELECT page_access_token FROM sellers WHERE id=:i"), {"i": s.id}).scalar()
        assert raw.startswith("enc1:") and "EAAG-secret" not in raw
        db.expire_all()
        assert db.get(Seller, s.id).page_access_token == "EAAG-secret"
        db.delete(s)
        db.commit()


def test_wrong_key_gives_none_not_crash(monkeypatch):
    monkeypatch.setattr(settings, "token_key", Fernet.generate_key().decode())
    s = Seller(name="x", email="x@x", page_access_token="tok")
    monkeypatch.setattr(settings, "token_key", Fernet.generate_key().decode())
    assert s.page_access_token is None


def test_plain_token_without_key(monkeypatch):
    monkeypatch.setattr(settings, "token_key", "")
    s = Seller(name="x", email="x@x", page_access_token="tok")
    assert s._page_token == "tok" and s.page_access_token == "tok"
