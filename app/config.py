"""App settings, read from the .env file (or environment variables)."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://chatbot:chatbot_dev_pw@localhost:5432/chatbot"
    redis_url: str = "redis://localhost:6379/0"

    # Messenger (Day 2)
    fb_verify_token: str = "change-me-verify-token"
    fb_app_secret: str = ""          # empty = skip signature check (local testing only!)
    graph_api_version: str = "v26.0"

    # Text matcher (Day 4)
    # "ngram": fast, offline, no download (default).
    # "sentence-transformers": better meaning match; needs:
    #   pip install sentence-transformers   (downloads the model on first run)
    embedder: str = "ngram"
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    faq_threshold: float = 0.55      # below this score the bot does not trust an FAQ match
    faq_threshold_intent: float = 0.35  # lower bar when the intent is clear (e.g. "delivery")
    product_threshold: float = 0.45  # below this score no product is matched

    # Chat manager (Day 5)
    offer_after: int = 3             # share an offer only after this many answered questions

    # Dashboard (Day 6)
    session_secret: str = "change-me-session-secret"
    cookie_secure: bool = False      # set True on the server (HTTPS only)


settings = Settings()
