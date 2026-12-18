from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Cấu hình ứng dụng, đọc từ biến môi trường hoặc file .env."""

    app_name: str = "Private-Retrieval-Docs"
    api_prefix: str = "/api"

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/retrieval"
    upload_dir: str = "./data/uploads"
    max_upload_mb: int = 20
    cors_origins: list[str] = ["http://localhost:3000"]

    embedding_dim: int = 1024
    chunk_size: int = 800
    chunk_overlap: int = 100
    top_k: int = 3
    similarity_threshold: float = 0.05

    api_key: str = ""
    auto_create_tables: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
