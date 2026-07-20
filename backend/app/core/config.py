from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", env_file_encoding="utf-8", extra="ignore")

    DATABASE_URL: str = "postgresql+psycopg2://hr_user:hr_password@localhost:5432/hr_recruitment"

    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    ANTHROPIC_API_KEY: str = ""
    LLM_MODEL: str = "claude-sonnet-5"

    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    CHROMA_PERSIST_DIR: str = "./storage/chroma"

    STORAGE_BACKEND: str = "local"
    LOCAL_STORAGE_DIR: str = "./storage"
    AWS_S3_BUCKET: str = ""
    AWS_REGION: str = ""
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""

    GOOGLE_CALENDAR_CREDENTIALS_JSON: str = ""
    MICROSOFT_CALENDAR_CLIENT_ID: str = ""
    MICROSOFT_CALENDAR_CLIENT_SECRET: str = ""

    WEIGHT_SKILLS: float = 0.4
    WEIGHT_EXPERIENCE: float = 0.25
    WEIGHT_EDUCATION: float = 0.15
    WEIGHT_LOCATION: float = 0.1
    WEIGHT_NOTICE: float = 0.1

    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    CORS_ORIGINS: str = "http://localhost:3000"


@lru_cache
def get_settings() -> Settings:
    return Settings()
