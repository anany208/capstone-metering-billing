import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./billing.db")
    STRIPE_SECRET_KEY: str = os.getenv("STRIPE_SECRET_KEY", "")
    STRIPE_WEBHOOK_SECRET: str = os.getenv("STRIPE_WEBHOOK_SECRET", "")
    STRIPE_PRO_PRICE_ID: str = os.getenv("STRIPE_PRO_PRICE_ID", "")
    SUCCESS_URL: str = os.getenv("SUCCESS_URL", "http://localhost:8000/v1/billing/success")
    CANCEL_URL: str = os.getenv("CANCEL_URL", "http://localhost:8000/v1/billing/cancel")

    # Pinned pricing constants in microcents (1 USD = 100_000_000 microcents)
    PRICE_PER_API_CALL_MICROCENTS: int = 10_000          # $0.0001 per API call
    PRICE_PER_1M_INPUT_MICROCENTS: int = 15_000_000      # $0.15 per 1M fresh input tokens
    PRICE_PER_1M_CACHED_MICROCENTS: int = 3_750_000      # $0.0375 per 1M cached input tokens
    PRICE_PER_1M_OUTPUT_MICROCENTS: int = 60_000_000     # $0.60 per 1M output + reasoning tokens


settings = Settings()

DATABASE_URL = settings.DATABASE_URL
STRIPE_SECRET_KEY = settings.STRIPE_SECRET_KEY
STRIPE_WEBHOOK_SECRET = settings.STRIPE_WEBHOOK_SECRET
STRIPE_PRO_PRICE_ID = settings.STRIPE_PRO_PRICE_ID
SUCCESS_URL = settings.SUCCESS_URL
CANCEL_URL = settings.CANCEL_URL
PRICE_PER_API_CALL_MICROCENTS = settings.PRICE_PER_API_CALL_MICROCENTS
PRICE_PER_1M_INPUT_MICROCENTS = settings.PRICE_PER_1M_INPUT_MICROCENTS
PRICE_PER_1M_CACHED_MICROCENTS = settings.PRICE_PER_1M_CACHED_MICROCENTS
PRICE_PER_1M_OUTPUT_MICROCENTS = settings.PRICE_PER_1M_OUTPUT_MICROCENTS
