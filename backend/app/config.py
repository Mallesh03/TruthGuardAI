from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "TruthGuard AI Backend"
    api_prefix: str = "/api/v1"
    debug: bool = True
    fake_news_model_path: Path = Path("./ai_models/truthguard_final_model")
    claim_classifier_model_path: Path = Path("./ai_models/truthguard_claim_classifier")
    claim_classifier_config_name: str = "truthguard_config.json"
    allow_model_fallback: bool = True
    history_db_path: Path = Path("./truthguard_history.db")
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173"

    # NewsAPI
    newsapi_key: str = ""

    # HuggingFace Inference API (for cloud deployment)
    hf_token: str = ""

    # Similarity model
    similarity_model: str = "all-MiniLM-L6-v2"

    def parsed_cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    model_config = SettingsConfigDict(
        env_prefix="TRUTHGUARD_",
        env_file=".env",
        extra="ignore",
    )


settings = Settings()
