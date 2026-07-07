from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(PROJECT_ROOT / ".env", ".env"),
        extra="ignore",
    )

    lta_account_key: str = ""
    lta_base_url: str = "https://datamall2.mytransport.sg/ltaodataservice"
    lta_timeout_seconds: float = 10.0


settings = Settings()
