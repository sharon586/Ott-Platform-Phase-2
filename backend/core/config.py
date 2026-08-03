from pydantic_settings import BaseSettings
from typing import List
import json
import os


class Settings(BaseSettings):
    # SQLite — zero setup, file created automatically in backend folder
    DATABASE_URL: str = "sqlite:///./ott_platform.db"
    SECRET_KEY: str = "arcticstream-super-secret-key-change-in-production-2025"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    API_KEY_EXPIRE_DAYS: int = 30
    MEDIA_BASE_PATH: str = "./media"
    CORS_ORIGINS: str = '["http://localhost:3000","http://127.0.0.1:5500","http://localhost:5500","http://localhost:8080"]'
    ADMIN_EMAIL: str = "admin@ottplatform.com"
    ADMIN_PASSWORD: str = "Admin@123"

    EMAIL_USERNAME: str
    EMAIL_PASSWORD: str
    SMTP_SERVER: str = "smtp.gmail.com"
    SMTP_PORT: int = 587

    @property
    def cors_origins_list(self) -> List[str]:
        try:
            return json.loads(self.CORS_ORIGINS)
        except Exception:
            return ["*"]

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
