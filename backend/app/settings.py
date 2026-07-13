"""Pydantic Settings — all DOCAI_* env vars."""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="DOCAI_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # App
    env: str = "development"
    log_level: str = "INFO"
    api_prefix: str = "/api/v1"
    allowed_origins: List[str] = Field(default_factory=lambda: ["*"])

    # Auth
    auth_enabled: bool = True
    admin_username: str = "admin@ledgerlens.ai"
    admin_password: str = "LedgerLens@123"
    auth_secret: str = "change-me-ledgerlens-secret"
    auth_token_ttl_minutes: int = 720

    # Postgres
    postgres_host: str = "postgres"
    postgres_port: int = 5432
    postgres_user: str = "docai"
    postgres_password: str = "docai"
    postgres_db: str = "docai"

    # Redis
    redis_host: str = "redis"
    redis_port: int = 6379
    redis_db: int = 0

    # MinIO
    minio_endpoint: str = "minio:9000"
    minio_public_endpoint: str = "localhost:9000"
    minio_access_key: str = "docai"
    minio_secret_key: str = "docai-secret"
    minio_bucket: str = "docai"
    minio_secure: bool = False

    # Qdrant
    qdrant_host: str = "qdrant"
    qdrant_port: int = 6333

    # Ollama
    ollama_host: str = "ollama"
    ollama_port: int = 11434
    ollama_vision_model: str = "qwen2.5-vl:7b"
    ollama_text_model: str = "llama3.2:3b"
    ollama_timeout_s: int = 180

    # OCR
    ocr_low_conf_threshold: float = 0.80
    ocr_dpi: int = 300
    ocr_prewarm: bool = True

    # Routing
    auto_approve_threshold: float = 0.95
    human_review_threshold: float = 0.85

    # RQ
    rq_queue: str = "documents"
    rq_result_ttl: int = 86400
    rq_failure_ttl: int = 604800

    @property
    def ollama_base(self) -> str:
        return f"http://{self.ollama_host}:{self.ollama_port}"

    @property
    def redis_url(self) -> str:
        return f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}"


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    logger.debug("settings loaded env=%s api=%s", s.env, s.api_prefix)
    return s
