from enum import Enum
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class PaymentMethod(str, Enum):
    invoice = "invoice"
    link = "link"


class FsmStorage(str, Enum):
    memory = "memory"
    redis = "redis"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Telegram
    bot_token: str
    webhook_host: str
    webhook_path: str = "/webhook/telegram"
    admin_chat_id: int

    # PostgreSQL
    postgres_user: str = "nagano"
    postgres_password: str
    postgres_db: str = "nagano_bot"
    postgres_host: str = "db"
    postgres_port: int = 5432

    # ЮКасса
    yukassa_shop_id: str
    yukassa_secret_key: str
    yukassa_return_url: str
    payment_method: PaymentMethod = PaymentMethod.link

    # App
    app_host: str = "0.0.0.0"
    app_port: int = 8080
    log_level: str = "INFO"
    fsm_storage: FsmStorage = FsmStorage.memory

    # Redis (optional)
    redis_url: str = "redis://redis:6379/0"

    @property
    def webhook_url(self) -> str:
        return f"{self.webhook_host}{self.webhook_path}"

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @field_validator("webhook_host")
    @classmethod
    def validate_webhook_host(cls, v: str) -> str:
        if not v.startswith("https://"):
            raise ValueError("WEBHOOK_HOST must start with https://")
        return v.rstrip("/")


settings = Settings()
