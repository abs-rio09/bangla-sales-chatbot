# Bangla Sales Chatbot

A multi-tenant Facebook Messenger chatbot for small F-commerce sellers in Bangladesh.
It understands **Bangla, Banglish and English** customer questions and replies in Bangla or English,
with facts taken only from each seller's own products and FAQs.

> Status: v1 in progress. Works end to end locally (dashboard + terminal chat). Messenger connection and server deploy are next.

## What v1 does

- **FAQ answers**: price, size, delivery, stock, COD, return, payment (bKash/Nagad) and more.
- **Product search**: finds the right product from a short, messy question (Banglish spelling too).
- **Human handover**: when the bot is not sure, or the customer asks for a person, the chat goes to the seller.
- **Seller dashboard**: products, FAQs, offers, chats, "Test the bot", unanswered questions, CSV import, settings.
- **Multi-tenant**: every table has `seller_id`, so many shops share one server.

Not in v1: payments, ordering, voice, WhatsApp.

## Stack

| Part | Tool |
| --- | --- |
| Web app + webhook | Python, FastAPI, Uvicorn |
| Database | PostgreSQL 16 + pgvector (SQLAlchemy 2, Alembic migrations) |
| Cache / chat state | Redis |
| Dashboard | Jinja2 templates |
| Messenger | Meta Graph API (Send API, webhook signature check) |
| Tests | pytest |

## Quick start (Ubuntu)

Needs Python 3.10+ (`python3 --version`), Docker and Docker Compose.

```bash
git clone https://github.com/abs-rio09/bangla-sales-chatbot.git
cd bangla-sales-chatbot
cp .env.example .env                     # settings (never commit .env)
docker compose up -d                     # PostgreSQL + pgvector + Redis
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m scripts.create_tables          # runs the database migrations
python -m scripts.seed_demo              # sample shop
uvicorn app.main:app --reload            # start the app
```

**Port 5432 already in use?** (another PostgreSQL on your machine) Use host port 5433:
in `docker-compose.yml` change `"5432:5432"` to `"5433:5432"`, and in `.env` change
`localhost:5432` to `localhost:5433` in `DATABASE_URL`. Then `docker compose up -d` again.

Then open:
- http://localhost:8000/health : should show `"status": "ok"`
- http://localhost:8000/dashboard : seller dashboard. **Demo login:** `demo@shop.local` / `demo1234`
- `python -m scripts.chat` : chat with the bot in the terminal
- `python -m scripts.test_chats` : 30 test chats, PASS/FAIL

## Tests

```bash
source .venv/bin/activate
pytest -q                                # needs docker compose up (DB + Redis)
python -m experiments.evaluate           # accuracy on held-out question sets
```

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

## Roadmap

1. Connect a real Facebook Page (Meta app, webhook, page token).
2. Deploy to a VPS with HTTPS (`docker-compose.prod.yml`, `Caddyfile`, see `DEPLOY.md`).
3. Load real products and FAQs for the first shop.
4. Later: find a product from a customer's photo, better Bangla embeddings, Meta app review for more shops.

## Security

- Secrets live only in `.env` (ignored by git). Copy from `.env.example`.
- Facebook page tokens are encrypted in the database (`TOKEN_KEY`).
- Every webhook call is checked with the app secret signature.
