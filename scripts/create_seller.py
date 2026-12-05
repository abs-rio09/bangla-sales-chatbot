"""Add a seller (one Facebook page) or update an existing one.

Example:
  python -m scripts.create_seller --name "My Shop" --email me@example.com \
      --password "secret123" --page-id 1234567890 --token "EAAG..."
"""
import argparse

from app import models  # noqa: F401
from app.db import SessionLocal
from app.models import Seller
from app.security import hash_password


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    p.add_argument("--email", required=True)
    p.add_argument("--password", help="dashboard password")
    p.add_argument("--page-id", help="Facebook page ID")
    p.add_argument("--token", help="page access token")
    a = p.parse_args()

    a.email = a.email.strip().lower()
    with SessionLocal() as db:
        seller = db.query(Seller).filter_by(email=a.email).first() or Seller(email=a.email)
        seller.name = a.name
        if a.password:
            seller.password_hash = hash_password(a.password)
        if a.page_id:
            seller.fb_page_id = a.page_id
        if a.token:
            seller.page_access_token = a.token
        db.add(seller)
        db.commit()
        print(f"Saved seller id={seller.id} name={seller.name} page={seller.fb_page_id}")


if __name__ == "__main__":
    main()
