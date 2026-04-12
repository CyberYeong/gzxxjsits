"""
高中信息技术智能辅导系统 - 核心配置
"""
import os
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # 应用基本配置
    app_name: str = "高中信息技术智能辅导系统"
    app_version: str = "1.0.0"
    debug: bool = True

    # 安全配置
    secret_key: str = "dev-secret-key-please-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440  # 24小时

    # MySQL
    mysql_host: str = "localhost"
    mysql_port: int = 3306
    mysql_user: str = "root"
    mysql_password: str = "password"
    mysql_db: str = "gzxxjsits"

    @property
    def database_url(self) -> str:
        return (
            f"mysql://{self.mysql_user}:{self.mysql_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_db}"
        )

    @property
    def tortoise_config(self) -> dict:
        return {
            "connections": {
                "default": {
                    "engine": "tortoise.backends.mysql",
                    "credentials": {
                        "host": self.mysql_host,
                        "port": self.mysql_port,
                        "user": self.mysql_user,
                        "password": self.mysql_password,
                        "database": self.mysql_db,
                        "charset": "utf8mb4",
                    },
                }
            },
            "apps": {
                "models": {
                    "models": [
                        "app.models.user",
                        "app.models.course",
                        "app.models.learning",
                        "app.models.assessment",
                        "app.models.system",
                    ],
                    "default_connection": "default",
                }
            },
            "use_tz": False,
            "timezone": "Asia/Shanghai",
        }

    # Redis
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_password: str = ""
    redis_db: int = 0

    @property
    def redis_url(self) -> str:
        if self.redis_password:
            return f"redis://:{self.redis_password}@{self.redis_host}:{self.redis_port}/{self.redis_db}"
        return f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}"

    # ChromaDB
    chroma_host: str = "localhost"
    chroma_port: int = 8001
    chroma_collection: str = "it_knowledge"

    # MinIO
    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_bucket: str = "gzxxjsits-resources"
    minio_secure: bool = False

    # Ollama / LLM
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3.5:latest"
    ollama_embed_model: str = "qwen3-embedding:latest"
    llm_temperature: float = 0.5
    llm_max_tokens: int = 2048
    llm_timeout: int = 30

    # 嵌入模型
    embed_model_name: str = "BAAI/bge-m3"
    embed_device: str = "cpu"

    # CORS
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000", "http://localhost:8080"]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
