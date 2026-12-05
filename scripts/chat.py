"""Chat with the bot in your terminal (no Facebook needed).

Run:  python -m scripts.chat            (uses the demo seller)
      python -m scripts.chat --email you@shop.com
Type 'exit' to stop. Type 'reset' to start a new chat.
"""
import argparse
import uuid

from app import models  # noqa: F401
from app.chat_manager import handle_message
from app.db import SessionLocal
from app.models import Seller


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--email", default="demo@shop.local")
    a = p.parse_args()
    psid = "terminal-" + uuid.uuid4().hex[:8]
    with SessionLocal() as db:
        seller = db.query(Seller).filter_by(email=a.email).first()
        if not seller:
            print("Seller not found. Run: python -m scripts.seed_demo")
            return
        print(f"Chatting with {seller.name}. Type 'exit' to stop.\n")
        while True:
            text = input("You: ").strip()
            if text == "exit":
                break
            if text == "reset":
                psid = "terminal-" + uuid.uuid4().hex[:8]
                print("(new chat)\n")
                continue
            if not text:
                continue
            reply = handle_message(db, seller, psid, text)
            print("Bot:", reply if reply else "(quiet: chat is with a human seller)", "\n")


if __name__ == "__main__":
    main()
