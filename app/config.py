"""App settings, read from the .env file (or environment variables)."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"     # "production" on the server: turns on safety checks
    database_url: str = "postgresql+psycopg://chatbot:chatbot_dev_pw@localhost:5432/chatbot"
    redis_url: str = "redis://localhost:6379/0"

    # Messenger (Day 2)
    fb_verify_token: str = "change-me-verify-token"
    fb_app_secret: str = ""          # empty = skip signature check (local testing only!)
    graph_api_version: str = "v26.0"
    token_key: str = ""              # encrypts page tokens in the database (see app/crypto.py)

    # Text matcher (Day 4)
    # "ngram": fast, offline, no download (default).
    # "sentence-transformers": better meaning match; needs:
    #   pip install sentence-transformers   (downloads the model on first run)
    embedder: str = "ngram"
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    faq_threshold: float = 0.55      # below this score the bot does not trust an FAQ match
    faq_threshold_intent: float = 0.35  # lower bar when the intent is clear (e.g. "delivery")
    faq_threshold_sure: float = 0.15  # bar when only one FAQ has the customer's topic word (Experiment 7)
    product_threshold: float = 0.45  # below this score no product is matched
    faq_keyword_boost: float = 0.1   # extra score per customer word found in an FAQ (Experiment 2)
    spell_fix: bool = True           # fix typos ("jamdni" -> "jamdani") using shop words (Experiment 2)

    # Chat manager (Day 5)
    offer_after: int = 3             # share an offer only after this many answered questions

    # Dashboard (Day 6)
    session_secret: str = "change-me-session-secret"
    cookie_secure: bool = False      # set True on the server (HTTPS only)


settings = Settings()


def check_production_settings(s: Settings) -> list[str]:
    """Problems that must be fixed before running on a real server."""
    problems = []
    if s.app_env != "production":
        return problems
    if s.session_secret.startswith("change-me") or len(s.session_secret) < 32:
        problems.append("SESSION_SECRET must be a long random value")
    if not s.fb_app_secret:
        problems.append("FB_APP_SECRET is empty (webhook signatures would not be checked)")
    if s.fb_verify_token.startswith("change-me"):
        problems.append("FB_VERIFY_TOKEN is still the example value")
    if not s.token_key:
        problems.append("TOKEN_KEY is empty (page tokens would be stored as plain text)")
    if not s.cookie_secure:
        problems.append("COOKIE_SECURE must be true (HTTPS)")
    return problems
