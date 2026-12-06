# Bangla Sales Chatbot

A Facebook Messenger chatbot for small F-commerce sellers in Bangladesh.
It understands Bangla, Banglish and English, and replies in Bangla or English.

## Quick start (Ubuntu, on your laptop)

Needs Python 3.10 or newer (`python3 --version`) and Docker.

```bash
cd ~/Desktop/projects/Fabrove/bangla-sales-chatbot
cp .env.example .env                     # settings
docker compose up -d                     # PostgreSQL + pgvector + Redis
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m scripts.create_tables          # make all tables
python -m scripts.seed_demo              # sample shop (demo@shop.local / demo1234)
pytest -q                                # all tests
uvicorn app.main:app --reload            # start the app
```

Then open:
- http://localhost:8000/health : should show `"status": "ok"`
- http://localhost:8000/dashboard : seller dashboard
- `python -m scripts.chat` : chat with the bot in the terminal
- `python -m scripts.test_chats` : 30 test chats, PASS/FAIL

## Folders

| Path | What it does |
| --- | --- |
| `app/main.py` | FastAPI app, `/health` |
| `app/models.py` | Database tables (every table has `seller_id`) |
| `app/webhook.py` | Messenger webhook (Day 2) |
| `app/messenger_api.py` | Signature check, Send API |
| `app/nlp/language.py` | Language and tone detection (Day 3) |
| `app/nlp/normalizer.py`, `banglish_words.py` | Banglish → Bangla (Day 3) |
| `app/nlp/intents.py` | price / size / delivery / human ... |
| `app/nlp/embedder.py` | Text → vector for pgvector (Day 4) |
| `app/matcher.py` | Find product or FAQ (Day 4) |
| `app/replies.py` | Short reply templates (Day 4) |
| `app/chat_manager.py` | Memory, offers later, handover (Day 5) |
| `app/dashboard.py`, `templates/` | Seller dashboard (Day 6) |
| `scripts/` | create tables, seed demo, add seller, chat, test chats |
| `migrations/` | Database migrations (Alembic). After changing `app/models.py`: `alembic revision --autogenerate -m "..."` then `python -m scripts.create_tables` |
| `experiments/` | Accuracy experiments and held-out test sets |
| `tests/` | pytest tests for every day |
| `Dockerfile`, `docker-compose.prod.yml`, `Caddyfile` | Server deploy (Day 7), see `DEPLOY.md` |

## Main rules the bot follows

- Facts only from the seller's database. Never guess prices or stock.
- Short replies, one fact per line.
- English question → English reply. Bangla or Banglish → Bangla reply. Never Banglish.
- Offers only after a few answered questions (`OFFER_AFTER`, default 3).
- Not sure, or the customer asks for a human → the chat goes to the seller, and the bot stays quiet until the seller gives it back.

## FAQ library (common customer questions)

`app/faq_library.py` has 15 FAQ topics that customers of Bangladeshi clothing pages
ask most (delivery charge/time, COD, bKash/Nagad, return, size chart, check before
paying, quality, phone, abroad, stitched/unstitched ...), each with many ways to ask
in Bangla, Banglish and English. Answers are templates with `[ ]` blanks.

```bash
python -m scripts.faq_library export my_faqs.csv     # or use data/faq_library.csv
# fill every [ ] blank in Excel / Google Sheets, save as CSV UTF-8
python -m scripts.faq_library import my_faqs.csv --email you@shop.com
```
Rows with blanks left are skipped, so the bot never sends made-up facts.
