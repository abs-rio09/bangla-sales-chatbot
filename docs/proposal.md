# Bangla Sales Chatbot — Project Proposal

Dec 6, 2026 · Abu Bakkar Siddik

> Project proposal for v1. Diagrams are in the [README](../README.md#architecture).

## 1. Introduction

Bangla Sales Chatbot is a Facebook Messenger chatbot for small F-commerce sellers in Bangladesh. It understands customer messages in Bangla, Banglish and English, and replies in Bangla or English, all day and night. It never replies in Banglish.

Many small sellers run their shop only on a Facebook page. Customers ask the same questions again and again: price, size, delivery charge and stock. The seller must reply by hand, so replies are slow and some customers leave.

This project builds one system that many sellers can use (multi-tenant). Each seller adds their products and FAQs in a simple dashboard. The bot then answers common questions and hands hard ones to a human. The first real user is a women's clothing business page.

## 2. Objectives

The main objective is to reduce the seller's manual reply work while giving customers fast, correct answers.

**Core rule:** every bot reply must be short but meaningful: only the facts the customer needs, nothing extra.

**Tone rule:** the bot talks like a friendly human seller. It matches the customer's tone: formal with a formal customer, casual and warm with a casual one. Each answer is specific and neatly arranged (one fact per line when there are several). Language rule: a question in English gets a reply in simple English; a question in Bangla or Banglish gets a reply in Bangla (Bangla script).

1. Understand customer questions in Bangla, Banglish and English, and answer common ones (price, size, delivery, stock) automatically in Bangla or English, never in Banglish. Every answer must be short, specific and clear, with exact facts (for example, "Price: 1,250 Taka", "Delivery inside Dhaka: 60 Taka, 1–2 days"), so customers understand it easily.
2. Let customers search products by name, type or price from Messenger.
3. Let customers send a product photo. The bot finds the matching product in the seller's catalog (website or dashboard) and replies with its price, size, colour, stock and details.
4. Share related offers (discount, combo deal, free delivery) only later in the chat, after the customer has got clear answers and is comfortable, never in the first reply.
5. Hand the chat to a human seller when the bot is not confident or the customer asks for a person.
6. Give each seller a simple dashboard to manage products, FAQs and handover chats.
7. Support many sellers on one system, with each seller's data kept separate (multi-tenant).
8. Launch v1 first with the women's clothing page as the pilot customer.

**Out of scope for v1:** payments, ordering, voice messages and WhatsApp.

## 3. Motivation

Small sellers lose customers because they cannot reply fast enough, and no simple local tool solves this in Bangla.

- **Slow replies lose sales.** Customers message many pages at once and buy from the one that replies first. A seller cannot stay online all day and night.
- **Same questions, again and again.** Most messages ask price, size, delivery charge or stock. These answers are fixed, so a bot can give them.
- **Language gap.** Customers write in Bangla, Banglish and English, often mixed. Most chatbot tools are built for English and do not understand Banglish well.
- **Cost.** Hiring a full-time person to reply to messages is too expensive for a small page.
- **Real need, real test.** The women's clothing page has this problem today, so the bot can be tested with real customers from day one.
- **Learning goal.** The project gives hands-on practice in NLP, backend development and system design.

## 4. Tools and Technology

The stack uses Python on Ubuntu, with free or low-cost tools that a student team can run.

| Area | Tool | Why |
| --- | --- | --- |
| Language | Python 3 | Main language; strong NLP libraries |
| Backend API | FastAPI | Fast, simple, good for webhooks |
| Messenger connection | Meta Messenger Platform (Graph API + webhooks) | Receive and send Facebook page messages |
| Database | PostgreSQL | Stores sellers, products, FAQs, chats; each row tagged by seller (multi-tenant) |
| Text understanding | Multilingual sentence embeddings (sentence-transformers) + pgvector | Match Bangla, Banglish and English questions to FAQs and products |
| Banglish handling | Banglish-to-Bangla normalizer (custom rules + word list) | Turn mixed text into one form before matching |
| Photo search | CLIP image embeddings + pgvector | Match a customer photo to the closest product image |
| Seller dashboard | HTML, CSS, JavaScript (simple web app served by FastAPI) | Sellers manage products, FAQs, offers and handovers |
| Cache and queue | Redis | Fast replies and background jobs |
| Testing | pytest / unittest | Test answers and API routes |
| Deployment | Docker on a low-cost VPS | Same setup on laptop and server |
| Version control | Git + GitHub | Track code and work in branches |

Final choices will be confirmed in the Architecture section.

## 5. System Design

Every customer message follows one path: clean it, match it, then reply or hand over to a human.

*(Diagram: see the [README](../README.md#architecture).)*

Key design decisions:

- **Facts come only from the seller's data.** Prices, stock and offers are read from the database, never guessed, so answers stay exact.
- **Confidence check.** If the match score is low, the bot does not guess; it hands the chat to the seller.
- **One system, many sellers.** Every product, FAQ and chat is tagged with a seller ID, so no seller sees another seller's data.
- **Fast reply target.** The bot should reply within a few seconds of a message.
- **Answer first, offer later.** The first reply answers only what the customer asked. The bot mentions an offer only after a few questions, when the customer is engaged (for example, asks about another product, size or delivery). This keeps the chat natural, not pushy.
- **Friendly, human-like talk.** The bot remembers what the customer asked earlier in the same chat, so the customer can ask follow-up questions ("ar onno color ache?") without repeating the product.

## 6. Architecture

The system has four layers: users, entry points, one backend server, and the data store.

*(Diagram: see the [README](../README.md#architecture).)*

- **Customer side:** messages travel through the Meta Messenger Platform to the backend webhook, and replies go back the same way.
- **Seller side:** the seller uses the web dashboard, which talks to the same backend through a REST API.
- **Backend:** four parts inside one FastAPI server. The chat manager decides what to say next, the text matcher and photo matcher find the answer.
- **Data:** PostgreSQL holds all seller data, with pgvector for text and image search. Redis keeps chats fast and runs background jobs.

## 7. Use Case Diagram

The system has two users: the customer, who asks and browses, and the seller, who manages data and takes over chats.

*(Diagram: see the [README](../README.md#architecture).)*

When a customer chooses "Ask for a human", or the bot is not confident, the chat moves to "Reply to handover chats" on the seller's side. Every use case must be simple enough that a first-time user needs no help.

## 8. Implementation

The system will be built in small working parts, each tested before the next one starts.

1. **Project setup:** Git repository, FastAPI skeleton, PostgreSQL and Redis running in Docker on Ubuntu.
2. **Database:** tables for sellers, products, product images, FAQs, offers, chats and messages. Every table has a seller ID.
3. **Messenger connection:** a Facebook test page, a Meta app and a webhook that receives a message and sends a simple reply.
4. **Language and tone detection:** detect English, Bangla or Banglish, and formal or casual style, to choose the reply language and tone.
5. **Banglish normalizer:** convert Banglish words to Bangla (for example, "dam koto" to "দাম কত") using rules and a word list.
6. **Text matcher:** turn FAQs, products and questions into embeddings, store them in pgvector, and find the closest match with a score.
7. **Reply builder:** fill short reply templates with exact facts from the database, in the chosen language and tone.
8. **Chat manager:** keep recent chat memory, decide when an offer can be shared, and trigger handover when confidence is low.
9. **Seller dashboard:** login, add or edit products, FAQs and offers, view chats and reply to handover chats.
10. **Photo matcher:** CLIP embeddings for product images and customer photos, matched in pgvector.
11. **Testing:** unit tests for each part, plus real test chats in Bangla, Banglish and English on the pilot page.
12. **Deployment:** run with Docker on a low-cost VPS, with HTTPS for the webhook.

## 9. Project Plan (7-Day Timeline)

A working v1 will be ready in 7 days, building one part per day. Update the Status column at the end of each day.

| Day | Goal | Tasks | Done when | Status |
| --- | --- | --- | --- | --- |
| 1 | Setup and database | Git repo, FastAPI skeleton, PostgreSQL (with pgvector) and Redis in Docker, create all tables | `/health` returns OK and all tables exist | Done (tested) |
| 2 | Messenger connection | Meta app, Facebook test page, webhook, ngrok tunnel for local testing | A message to the test page gets an automatic "Hello" reply | Code done (Meta mocked); needs your Meta app |
| 3 | Language detection and Banglish normalizer | Detect English, Bangla or Banglish and the tone; Banglish-to-Bangla rules and word list | "dam koto" becomes "দাম কত", and 20 test sentences get the right language | Done (tested) |
| 4 | Text matcher and reply builder | Add 20 FAQs and products from the clothing page, make embeddings, search in pgvector, short reply templates | Price, size, delivery and stock questions get a correct short reply in Messenger | Done (tested with sample data) |
| 5 | Chat manager | Recent chat memory, "answer first, offer later" rule, handover when confidence is low | A follow-up question works, an offer appears only after a few questions, and "human chai" hands the chat over | Done (tested) |
| 6 | Seller dashboard (basic) | Login, add or edit products, FAQs and offers, list of handover chats | A new FAQ added in the dashboard is answered by the bot | Done (tested) |
| 7 | Testing and deployment | 30 test chats in Bangla, Banglish and English, fix bugs, Docker on a VPS with HTTPS | The bot runs on the server and replies on the test page | Tests and deploy files done; needs your VPS |

**After day 7:** the photo matcher (CLIP) and Meta app review for the live clothing page come next, because they do not fit in 7 days.
