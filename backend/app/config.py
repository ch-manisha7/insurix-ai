
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    groq_api_key: str = ""

    groq_model: str = "llama-3.3-70b-versatile"

    database_path: str = "./data/insureflow.db"

    upload_dir: str = "./data/uploads"

    vector_dir: str = "./data/vectors"

    embedding_model: str = (
        "sentence-transformers/all-MiniLM-L6-v2"
    )

    cors_origins: str = "http://localhost:5173"

    max_review_retries: int = 2

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()
