from pathlib import Path
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent
WORKSPACE_ROOT = BASE_DIR.parent
DEMO_TARGET_DIR = BASE_DIR / "demo_target"
DEFAULT_DB_PATH = BASE_DIR / "bughunter.db"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(WORKSPACE_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "BugHunter"
    app_version: str = "1.0.0"
    debug: bool = False

    # Database
    database_url: str = f"sqlite:///{DEFAULT_DB_PATH.as_posix()}"

    # Ollama AI settings
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "llama3.2"
    ollama_enabled: bool = True
    ollama_timeout_seconds: int = Field(default=25, ge=1, le=120)
    ai_provider: str = "ollama"
    ai_base_url: str = ""
    ai_api_key: str = ""
    ai_model: str = ""
    ai_timeout_seconds: int = Field(default=25, ge=1, le=120)

    # Security & allowlist
    allowed_hosts: str = "localhost,127.0.0.1,::1"
    allow_localhost_only: bool = True
    max_upload_size_mb: int = 25
    max_uncompressed_size_mb: int = 100
    max_zip_files: int = 2000
    scan_timeout_seconds: int = 120
    api_request_timeout_seconds: int = 10
    playwright_timeout_seconds: int = 30

    # CORS
    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,"
        "http://127.0.0.1:4173,https://team404-name-not-found.vercel.app"
    )

    @property
    def allowed_hosts_list(self) -> List[str]:
        return [h.strip().lower() for h in self.allowed_hosts.split(",") if h.strip()]

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
