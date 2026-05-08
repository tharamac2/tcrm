from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator
from typing import List


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "Tharamac CRM"
    DEBUG: bool = False

    MYSQL_ROOT_PASSWORD: str = "rootpassword"
    MYSQL_DATABASE: str = "tharamac_crm"
    MYSQL_USER: str = "tharamac_user"
    MYSQL_PASSWORD: str = "tharamac_password"

    DATABASE_URL: str = "mysql+aiomysql://tharamac_user:tharamac_password@db:3306/tharamac_crm"
    DATABASE_URL_SYNC: str = "mysql+pymysql://tharamac_user:tharamac_password@db:3306/tharamac_crm"

    REDIS_URL: str = "redis://redis:6379/0"
    CELERY_BROKER_URL: str = "redis://redis:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://redis:6379/2"

    JWT_SECRET_KEY: str = "change-this-to-a-256-bit-secret-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_EXPIRY_MINUTES: int = 30
    JWT_REFRESH_EXPIRY_DAYS: int = 7

    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = "noreply@tharamac.com"
    SMTP_PASSWORD: str = ""

    ESCALATION_SLA_HOURS: int = 4
    COMPANY_NAME: str = "Tharamac"
    DEFAULT_CURRENCY: str = "INR"
    TIMEZONE: str = "Asia/Kolkata"

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors(cls, v: str) -> str:
        return v

    def get_cors_origins(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]


settings = Settings()
