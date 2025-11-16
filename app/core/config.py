import os
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()


class Settings:
    def __init__(self) -> None:
        # Basic
        self.PROJECT_NAME = "Storycraft API"
        self.DEBUG = os.getenv("DEBUG", "False").lower() == "true"

        # JWT / Auth
        self.SECRET_KEY = os.getenv("SECRET_KEY", "CHANGE_ME_SUPER_SECRET_KEY")
        self.JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
        self.ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "10080"))

        # Database
        self.DATABASE_URL = os.getenv("DATABASE_URL")
        if not self.DATABASE_URL:
            raise ValueError("DATABASE_URL env var is required")

        # OpenAI / Sora 2
        self.OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
        self.OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL")

        # Google OAuth
        self.GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
        self.GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
        self.GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI")

        # SMTP
        self.SMTP_USERNAME = os.getenv("SMTP_USERNAME")
        self.SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
        self.SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
        self.SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
        self.SMTP_USE_TLS = os.getenv("SMTP_USE_TLS", "true").lower() == "true"

        # CORS / frontend
        self.FRONTEND_ORIGINS = [o for o in os.getenv("FRONTEND_ORIGINS", "").split(",") if o]
        self.CORS_ORIGINS = [o for o in os.getenv("CORS_ORIGINS", "").split(",") if o]
        self.PORT = int(os.getenv("PORT", "8000"))

        # Storage
        self.STORAGE_BACKEND = os.getenv("STORAGE_BACKEND", "local")
        self.STORAGE_LOCAL_PATH = os.getenv("STORAGE_LOCAL_PATH", "./data/videos")

        # Credits
        self.INITIAL_CREDITS = int(os.getenv("INITIAL_CREDITS", "100"))
        self.FREE_CREDITS_ENABLED = os.getenv("FREE_CREDITS_ENABLED", "true").lower() == "true"

        # Billing minimums
        self.MIN_TOPUP_RUB = float(os.getenv("MIN_TOPUP_RUB", "50"))
        self.MIN_TOPUP_KZT = float(os.getenv("MIN_TOPUP_KZT", "325"))
        self.MIN_TOPUP_USD = float(os.getenv("MIN_TOPUP_USD", "0.6"))

        # Credit rates so что 50 RUB / 325 KZT / 0.6 USD -> 100 credits
        self.CREDIT_RATE_RUB = float(os.getenv("CREDIT_RATE_RUB", str(100.0 / 50.0)))
        self.CREDIT_RATE_KZT = float(os.getenv("CREDIT_RATE_KZT", str(100.0 / 325.0)))
        self.CREDIT_RATE_USD = float(os.getenv("CREDIT_RATE_USD", str(100.0 / 0.6)))


def credit_rate_for_currency(settings: Settings, currency: str) -> float:
    c = currency.upper()
    if c == "RUB":
        return settings.CREDIT_RATE_RUB
    if c == "KZT":
        return settings.CREDIT_RATE_KZT
    if c == "USD":
        return settings.CREDIT_RATE_USD
    # по умолчанию — как USD
    return settings.CREDIT_RATE_USD


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
