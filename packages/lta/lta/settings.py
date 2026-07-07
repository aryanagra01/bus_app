from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


def _discover_env_files() -> tuple[str, ...]:
    candidates: list[Path] = []

    for start in (Path.cwd(), Path(__file__).resolve()):
        for parent in (start, *start.parents):
            env_file = parent / ".env"
            if env_file.exists() and env_file not in candidates:
                candidates.append(env_file)

    candidates.append(Path(".env"))
    return tuple(str(path) for path in candidates)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_discover_env_files(),
        extra="ignore",
    )

    lta_account_key: str = ""
    lta_base_url: str = "https://datamall2.mytransport.sg/ltaodataservice"
    lta_timeout_seconds: float = 10.0


settings = Settings()
