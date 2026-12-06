<div align="center">

# 🛍️ Bangla Sales Chatbot

**A Facebook Messenger sales assistant for small F-commerce sellers in Bangladesh.**
It understands Bangla, Banglish and English, and answers in short, exact Bangla or English.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16%20%2B%20pgvector-4169E1?logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-7-DC382D?logo=redis&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-compose-2496ED?logo=docker&logoColor=white)
![Status](https://img.shields.io/badge/status-v1%20in%20progress-orange)

[Proposal](docs/proposal.md) · [Architecture](#architecture) · [Quick start](#quick-start) · [Roadmap](#roadmap)

</div>

<p align="center">
  <img src="docs/screenshots/test_bot.png" alt="Testing the bot with Banglish questions in the seller dashboard" width="720">
</p>

## Table of contents

- [The problem](#the-problem)
- [Goals](#goals)
- [Features (v1)](#features-v1)
- [How the bot replies](#how-the-bot-replies)
- [Architecture](#architecture)
- [Tech stack](#tech-stack)
- [Data model](#data-model)
- [Quick start](#quick-start)
- [Using the bot](#using-the-bot)
- [Testing and accuracy](#testing-and-accuracy)
- [Project structure](#project-structure)
- [Deployment](#deployment)
- [Roadmap](#roadmap)
- [Security](#security)
- [Author](#author)

## The problem

Many small sellers in Bangladesh run their whole shop on a Facebook page. Customers ask the same
questions again and again (price, size, delivery charge, stock), often in mixed Bangla and Banglish.
The seller must reply by hand, so replies are slow and customers buy from the page that answers first.
Most chatbot tools are built for English and do not understand Banglish.

This project builds **one system that many sellers can use** (multi-tenant). Each seller adds products
and FAQs in a simple dashboard. The bot answers common questions in seconds and hands hard ones to a human.
The first pilot is a women's clothing page. Full details: **[Project proposal](docs/proposal.md)**.

## Goals

1. Understand customer questions in **Bangla, Banglish and English** and answer common ones automatically.
2. Reply in **Bangla or simple English, never Banglish**: short, specific, one fact per line.
3. Let customers **search products** by name, type, colour or price from Messenger.
4. **Hand the chat to a human** when the bot is not confident or the customer asks for a person.
5. Give each seller a **simple dashboard** to manage products, FAQs, offers and chats.
6. Keep **each seller's data separate** on one shared system.

## Features (v1)

| Feature | What it does |
| --- | --- |
| 💬 FAQ answers | Price, size, delivery charge and time, stock, COD, bKash/Nagad, return, and more |
| 🔎 Product search | Finds the right product from short, messy questions ("lal kurti dam koto apu?") |
| 🔤 Banglish normalizer | Turns Banglish into Bangla ("dam koto" → "দাম কত") before matching |
| 🧠 Chat memory | Follow-up questions work ("ar onno color ache?") without repeating the product |
| 🎁 Offers, not pushy | Offers appear only after a few answered questions, never in the first reply |
| 🙋 Human handover | Low confidence or "human chai" → the chat goes to the seller, the bot stays quiet |
| 📊 Seller dashboard | Products, FAQs, offers, chats, Test the bot, unanswered questions, CSV import, settings |
| 🏪 Multi-tenant | Every table has `seller_id`; sellers never see each other's data |

**Not in v1:** payments, ordering, voice messages, WhatsApp.

## How the bot replies

- **Facts only from the seller's database.** Prices, stock and offers are never guessed.
- **Short and specific.** Only what the customer asked, one fact per line.
- **Language follows the customer.** English question → English reply. Bangla or Banglish → Bangla reply.
- **Matches the tone.** Friendly and casual with a casual customer, polite with a formal one.
- **Answer first, offer later.** Offers only after a few answered questions (`offer_after`, default 3).
- **Not sure? Ask a human.** The chat moves to the seller instead of a wrong answer.

## Architecture

Four layers: users, entry points, one FastAPI backend, and the data store.

```mermaid
flowchart LR
    C["🛒 Customer<br/>(Messenger)"] --> M["Meta Messenger<br/>Platform"]
    M -->|webhook| W
    S["🏪 Seller<br/>(browser)"] --> D

    subgraph B["FastAPI backend"]
        W["Webhook<br/>signature check"] --> CM["Chat manager<br/>memory · offers · handover"]
        CM --> NLP["Language + tone detection<br/>Banglish normalizer"]
        NLP --> TM["Text matcher<br/>intents + embeddings"]
        TM --> R["Reply builder<br/>short templates"]
        D["Seller dashboard<br/>Jinja2"]
    end

    TM --> PG[("PostgreSQL<br/>+ pgvector")]
    D --> PG
    CM --> RD[("Redis<br/>chat state")]
    R -->|Send API| M
```

### Message flow

Every customer message follows one path: clean it, match it, then reply or hand over.

```mermaid
flowchart TD
    A["Customer message"] --> B{"Bot on and chat<br/>not with seller?"}
    B -- no --> Z["Stay quiet<br/>(seller replies)"]
    B -- yes --> C["Detect language and tone"]
    C --> D["Normalize Banglish → Bangla"]
    D --> E["Find intent + match product / FAQ"]
    E --> F{"Confident match?"}
    F -- yes --> G["Fill a short reply with facts<br/>from the seller's data"]
    G --> H["Send reply (offer only after<br/>a few questions)"]
    F -- no --> I["Hand over to seller<br/>and tell the customer"]
```

## Tech stack

| Area | Tool | Why |
| --- | --- | --- |
| Language | Python 3.10+ | Main language; strong NLP libraries |
| Backend API + webhook | FastAPI, Uvicorn | Fast, simple, good for webhooks |
| Database | PostgreSQL 16, SQLAlchemy 2, Alembic | Sellers, products, FAQs, chats; migrations |
| Vector search | pgvector | Match questions to FAQs and products |
| Text embeddings | Character n-gram embedder (default), sentence-transformers (optional) | Works offline; a multilingual model can be switched on |
| Fuzzy matching | RapidFuzz | Handles Banglish spelling mistakes |
| Cache / chat state | Redis | Fast replies, recent chat memory |
| Dashboard | Jinja2 templates, plain CSS | No JavaScript build step |
| Messenger | Meta Graph API (v26.0) | Webhook in, Send API out |
| Security | Fernet (cryptography), itsdangerous | Encrypted page tokens, signed sessions |
| Tests | pytest | Unit and end-to-end chat tests |
| Deploy | Docker Compose, Caddy (HTTPS) | Same setup on laptop and VPS |

## Data model

Every table carries `seller_id`, so one database serves many shops safely.

```mermaid
erDiagram
    SELLER ||--o{ PRODUCT : sells
    SELLER ||--o{ FAQ : answers
    SELLER ||--o{ OFFER : runs
    SELLER ||--o{ CONVERSATION : has
    PRODUCT ||--o{ PRODUCT_IMAGE : shows
    CONVERSATION ||--o{ MESSAGE : contains

    SELLER { int id string name string email string fb_page_id string page_access_token "encrypted" bool bot_enabled int offer_after }
    PRODUCT { int id int seller_id string name string category int price string sizes string colors int stock vector embedding }
    FAQ { int id int seller_id string question string answer_bn string answer_en vector embedding }
    OFFER { int id int seller_id int product_id string title string details_bn bool is_active }
    CONVERSATION { int id int seller_id string customer_psid string status int questions_answered }
    MESSAGE { int id int conversation_id string sender string text string language float confidence bool needs_human }
```

## Quick start

Needs **Python 3.10+** (`python3 --version`), **Docker** and **Docker Compose**, on Ubuntu or any Linux/macOS.

```bash
git clone https://github.com/abs-rio09/bangla-sales-chatbot.git
cd bangla-sales-chatbot
cp .env.example .env                     # settings (never commit .env)
docker compose up -d                     # PostgreSQL + pgvector + Redis
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m scripts.create_tables          # runs the database migrations
python -m scripts.seed_demo              # sample shop with products and FAQs
uvicorn app.main:app --reload            # start the app
```

> **Port 5432 already in use?** (another PostgreSQL on your machine) Use host port 5433:
> in `docker-compose.yml` change `"5432:5432"` to `"5433:5432"`, and in `.env` change
> `localhost:5432` to `localhost:5433` in `DATABASE_URL`. Then run `docker compose up -d` again.

Then open:

| URL / command | What you get |
| --- | --- |
| http://localhost:8000/health | `{"status": "ok"}` |
| http://localhost:8000/dashboard | Seller dashboard. **Demo login:** `demo@shop.local` / `demo1234` |
| `python -m scripts.chat` | Chat with the bot in the terminal |
| `python -m scripts.test_chats` | 30 scripted test chats, PASS/FAIL |

## Using the bot

1. Log in to the dashboard and add your **products** (or import a CSV) and **FAQs**.
2. Open **Test the bot** and ask like a customer, in Bangla, Banglish or English. Nothing is sent to Facebook.
3. Check **Unanswered** to see questions the bot handed over, then add the missing FAQ.
4. In **Settings**, turn the bot on or off and choose when offers may appear.

<p align="center">
  <img src="docs/screenshots/home.png" alt="Dashboard home" width="45%">
  <img src="docs/screenshots/products.png" alt="Products list" width="45%">
</p>

### FAQ library (common customer questions)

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

## Testing and accuracy

```bash
source .venv/bin/activate
pytest -q                                # unit + chat tests (needs docker compose up)
python -m experiments.evaluate           # accuracy on held-out question sets (--set2 … --set5)
```

- **164 tests** cover every part: database, webhook, language detection, normalizer, matcher, chat manager, dashboard, migrations.
- **Held-out accuracy** (questions the bot never saw while tuning): set 1 96%, set 2 98%, set 3 79%, set 4 99%, set 5 90%.
- Experiments are only adopted if they improve accuracy with no new wrong answers. See [`experiments/`](experiments/README.md).

## Project structure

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

## Deployment

The server setup uses Docker Compose with Caddy for automatic HTTPS (Meta needs an HTTPS webhook).
Step by step: **[DEPLOY.md](DEPLOY.md)**.

```bash
docker compose -f docker-compose.prod.yml up -d --build
```

## Roadmap

v1 is planned as a 7-day build ([proposal, section 9](docs/proposal.md#9-project-plan-7-day-timeline)).

| Day | Goal | Status |
| --- | --- | --- |
| 1 | Setup and database | ✅ Done |
| 2 | Messenger connection | 🟡 Code done, needs a Meta app and test page |
| 3 | Language detection and Banglish normalizer | ✅ Done |
| 4 | Text matcher and reply builder | ✅ Done |
| 5 | Chat manager (memory, offers, handover) | ✅ Done |
| 6 | Seller dashboard | ✅ Done |
| 7 | Testing and deployment | 🟡 Tests and deploy files done, needs a VPS |

**Next:**

- [ ] Connect a real Facebook Page (Meta app, webhook, page token)
- [ ] Deploy to a VPS with HTTPS
- [ ] Load real products and FAQs for the pilot shop
- [ ] Photo search: find a product from a customer's photo (CLIP + pgvector)
- [ ] Better Bangla embeddings (multilingual sentence-transformers)
- [ ] Meta app review so more shops can use it

## Security

- Secrets live only in `.env`, which git ignores. Start from `.env.example`.
- Facebook page tokens are encrypted in the database (`TOKEN_KEY`, Fernet).
- Every webhook call is checked against the Meta app secret signature.
- Dashboard sessions are signed; passwords are hashed.
- Every query is filtered by `seller_id`.

## Author

**Abu Bakkar Siddik** · CSE student · [@abs-rio09](https://github.com/abs-rio09)

Built as a real product for Bangladeshi F-commerce and as a hands-on project in NLP, backend development and system design.
