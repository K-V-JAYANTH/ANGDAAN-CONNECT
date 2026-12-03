"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")


class Settings:
    """Typed runtime settings with safe hackathon defaults."""

    def __init__(self) -> None:
        self.app_name: str = os.getenv("APP_NAME", "ANGDAAN CONNECT")
        self.app_env: str = os.getenv("APP_ENV", "development")
        self.secret_key: str = os.getenv(
            "SECRET_KEY", "angdaan-dev-ephemeral-secret-change-in-production"
        )
        default_db_path = (BASE_DIR / "data" / "angdaan_connect.db").as_posix()
        self.database_url: str = os.getenv(
            "DATABASE_URL", f"sqlite:///{default_db_path}"
        )
        self.llm_provider: str = os.getenv("LLM_PROVIDER", "demo").strip().lower()
        self.gemini_api_key: str = os.getenv("GEMINI_API_KEY", "").strip()
        self.gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
        self.openai_api_key: str = os.getenv("OPENAI_API_KEY", "").strip()
        self.openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
        self.rate_limit_per_minute: int = int(
            os.getenv("RATE_LIMIT_PER_MINUTE", "45")
        )
        self.frontend_dir: Path = BASE_DIR / "frontend"
        self.data_dir: Path = BASE_DIR / "data"


@lru_cache
def get_settings() -> Settings:
    """Return cached settings singleton."""
    return Settings()
