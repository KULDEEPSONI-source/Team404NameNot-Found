import json
from typing import Any, Dict, List
import httpx
from sqlalchemy.orm import Session
from app.config import settings
from app.models.app_setting import AppSetting
from app.security.safe_execution import find_executable
from app.security.target_allowlist import validate_origin_or_host_entry


SETTING_KEYS = {
    "ollama_base_url",
    "ollama_model",
    "ollama_enabled",
    "allowed_hosts",
    "allow_localhost_only",
    "scan_timeout_seconds",
}


def get_runtime_settings(db: Session) -> Dict[str, Any]:
    rows = {r.key: r.value for r in db.query(AppSetting).all()}

    def _bool(val: str | None, default: bool) -> bool:
        if val is None:
            return default
        return val.strip().lower() in {"1", "true", "yes", "on"}

    allowed_hosts = settings.allowed_hosts_list
    if "allowed_hosts" in rows:
        try:
            parsed = json.loads(rows["allowed_hosts"])
            if isinstance(parsed, list):
                allowed_hosts = [str(h).strip().lower() for h in parsed if str(h).strip()]
        except json.JSONDecodeError:
            allowed_hosts = [h.strip().lower() for h in rows["allowed_hosts"].split(",") if h.strip()]

    return {
        "ollama_base_url": rows.get("ollama_base_url", settings.ollama_base_url),
        "ollama_model": rows.get("ollama_model", settings.ollama_model),
        "ollama_enabled": _bool(rows.get("ollama_enabled"), settings.ollama_enabled),
        "allowed_hosts": allowed_hosts,
        "allow_localhost_only": _bool(rows.get("allow_localhost_only"), settings.allow_localhost_only),
        "scan_timeout_seconds": int(rows.get("scan_timeout_seconds", settings.scan_timeout_seconds)),
    }


def save_runtime_settings(db: Session, payload: Dict[str, Any]) -> Dict[str, Any]:
    cleaned_hosts: List[str] = []
    for entry in payload.get("allowed_hosts", []):
        norm = validate_origin_or_host_entry(str(entry))
        if norm and norm not in cleaned_hosts:
            cleaned_hosts.append(norm)
    if not cleaned_hosts:
        cleaned_hosts = ["localhost", "127.0.0.1", "::1"]

    to_store = {
        "ollama_base_url": str(payload.get("ollama_base_url", settings.ollama_base_url)).rstrip("/"),
        "ollama_model": str(payload.get("ollama_model", settings.ollama_model)).strip() or settings.ollama_model,
        "ollama_enabled": "true" if payload.get("ollama_enabled", True) else "false",
        "allowed_hosts": json.dumps(cleaned_hosts),
        "allow_localhost_only": "true" if payload.get("allow_localhost_only", True) else "false",
        "scan_timeout_seconds": str(int(payload.get("scan_timeout_seconds", settings.scan_timeout_seconds))),
    }

    for k, v in to_store.items():
        existing = db.get(AppSetting, k)
        if existing:
            existing.value = v
        else:
            db.add(AppSetting(key=k, value=v))
    db.commit()
    return get_runtime_settings(db)


def check_ollama_status(base_url: str) -> tuple[bool, List[str]]:
    try:
        with httpx.Client(timeout=2.0) as client:
            resp = client.get(f"{base_url.rstrip('/')}/api/tags")
            if resp.status_code == 200:
                data = resp.json()
                models = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
                return True, models
    except Exception:
        pass
    return False, []


def check_playwright_available() -> bool:
    try:
        import playwright  # noqa: F401
        return True
    except ImportError:
        return False


def get_tool_capabilities(base_url: str) -> Dict[str, Any]:
    ollama_ok, models = check_ollama_status(base_url)
    return {
        "ollama_available": ollama_ok,
        "available_models": models,
        "semgrep_available": find_executable("semgrep") is not None,
        "bandit_available": find_executable("bandit") is not None,
        "playwright_available": check_playwright_available(),
    }
