from typing import List
from pydantic import BaseModel, Field


class SettingsPayload(BaseModel):
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "llama3.2"
    ollama_enabled: bool = True
    allowed_hosts: List[str] = Field(default_factory=lambda: ["localhost", "127.0.0.1", "::1"])
    allow_localhost_only: bool = True
    scan_timeout_seconds: int = Field(default=120, ge=15, le=600)


class SettingsResponse(SettingsPayload):
    ollama_available: bool = False
    available_models: List[str] = Field(default_factory=list)
    ai_provider: str = "ollama"
    ai_model: str = "llama3.2"
    ai_available: bool = False
    ai_status: str = "AI provider status unavailable."
    semgrep_available: bool = False
    bandit_available: bool = False
    playwright_available: bool = False
