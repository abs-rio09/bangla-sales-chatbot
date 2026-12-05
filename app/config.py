"""App settings, read from the .env file."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str = "postgresql+psycopg://chatbot:chatbot_dev_pw@localhost:5432/chatbot"
    redis_url: str = "redis://localhost:6379/0"


settings = Settings()
