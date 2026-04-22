from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # App
    APP_NAME: str = "DocQA"
    SECRET_KEY: str = "change-me-in-production-very-secret-key-123"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # Hugging Face
    HF_API_KEY: str = ""
    HF_LLM_MODEL: str = "meta-llama/Llama-2-7b-chat-hf"
    HF_EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"

    # MongoDB
    MONGODB_URL: str = "mongodb://mongo:27017"
    MONGODB_DB: str = "docqa"

    # Redis
    REDIS_URL: str = "redis://redis:6379"

    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 30

    # File uploads
    UPLOAD_DIR: str = "/tmp/uploads"
    MAX_FILE_SIZE_MB: int = 100

    class Config:
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
