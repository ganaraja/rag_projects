from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "The Pharmacovigilance Monitor"
    environment: str = "development"
    database_url: str = "postgresql+asyncpg://pharmacovigilance:pharmacovigilance@localhost:5443/pharmacovigilance"
    qdrant_url: str = "http://localhost:6344"
    qdrant_collection: str = "pharmacovigilance_chunks"
    qdrant_enabled: bool = True
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3.8:27b"
    ollama_enabled: bool = False
    # Generous defaults: a 27B model on Apple silicon takes ~20s per call.
    ollama_plan_timeout: float = 90.0
    ollama_synthesis_timeout: float = 120.0
    openrouter_api_key: str | None = None
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_model: str = "google/gemini-2.0-flash-001"
    openrouter_enabled: bool = False
    embedding_model: str = "BAAI/bge-small-en-v1.5"

    model_config = SettingsConfigDict(
        env_prefix="PHARMAVIGILANCE_",
        env_file=".env",
        extra="ignore"
    )


settings = Settings()
