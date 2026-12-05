# Deploy to a server (Day 7)

You need: a small VPS with Ubuntu (1 GB RAM is enough), a domain name
(for example `bot.yourshop.com`) pointing to the server's IP, and your Meta app.

## 1. On the server: install Docker

```bash
sudo apt update && sudo apt install -y docker.io docker-compose-v2 git
sudo usermod -aG docker $USER && newgrp docker
```

## 2. Get the code and make the settings file

```bash
git clone <your-repo-url> bangla-sales-chatbot
cd bangla-sales-chatbot
cp .env.example .env
nano .env
```

Fill these in `.env`:

```
DOMAIN=bot.yourshop.com
POSTGRES_PASSWORD=<long random password>
SESSION_SECRET=<python3 -c "import secrets; print(secrets.token_hex(32))">
FB_VERIFY_TOKEN=<any secret word>
FB_APP_SECRET=<Meta app > App settings > Basic > App secret>
TOKEN_KEY=<python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())">
```

Keep a copy of `TOKEN_KEY` somewhere safe. If it is lost, add the page token again.

The app refuses to start if these are missing or still the example values.

## 3. Start everything

```bash
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml exec app python -m scripts.create_tables
curl https://bot.yourshop.com/health
```

Caddy gets the HTTPS certificate by itself (ports 80 and 443 must be open).

## 4. Add your shop

```bash
docker compose -f docker-compose.prod.yml exec app python -m scripts.create_seller \
  --name "Your Shop" --email you@example.com --password "<strong password>" \
  --page-id <Facebook page ID> --token "<page access token>"
```

## 5. Connect Meta

In the Meta app: Messenger > Settings > Webhooks:
- Callback URL: `https://bot.yourshop.com/webhook`
- Verify token: the same `FB_VERIFY_TOKEN`
- Subscribe the page to `messages` and `message_echoes` (echoes let the bot step back when you reply from the Facebook inbox).

## Update later

```bash
git pull && docker compose -f docker-compose.prod.yml up -d --build
```

## Backup the database

```bash
docker compose -f docker-compose.prod.yml exec db pg_dump -U chatbot chatbot > backup-$(date +%F).sql
```
