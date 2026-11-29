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

    ollama_base_url = rows.get("ollama_base_url", settings.ollama_base_url)
    ollama_model = rows.get("ollama_model", settings.ollama_model)
    provider = settings.ai_provider.strip().lower()
    if provider in {"openai", "openai_compatible", "openai-compatible"}:
        provider = "openai-compatible"
        ai_base_url = settings.ai_base_url.strip()
        ai_model = settings.ai_model.strip()
    elif provider == "ollama":
        ai_base_url = settings.ai_base_url.strip() or ollama_base_url
        ai_model = settings.ai_model.strip() or ollama_model
    else:
        ai_base_url = settings.ai_base_url.strip()
        ai_model = settings.ai_model.strip()

    return {
        "ollama_base_url": ollama_base_url,
        "ollama_model": ollama_model,
        "ollama_enabled": _bool(rows.get("ollama_enabled"), settings.ollama_enabled),
        "ai_provider": provider,
        "ai_base_url": ai_base_url,
        "ai_model": ai_model,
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
        with httpx.Client(timeout=httpx.Timeout(3.0)) as client:
            resp = client.get(f"{base_url.rstrip('/')}/api/tags")
            if resp.status_code == 200:
                data = resp.json()
                models = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
                return True, models
    except Exception:
        pass
    return False, []


def check_openai_compatible_status(base_url: str, api_key: str) -> tuple[bool, List[str], str]:
    if not base_url:
        return False, [], "AI_BASE_URL is not configured; deterministic fallback active."
    if not api_key:
        return False, [], "AI_API_KEY is not configured on the backend; deterministic fallback active."

    try:
        with httpx.Client(timeout=httpx.Timeout(3.0)) as client:
            response = client.get(
                f"{base_url.rstrip('/')}/models",
                headers={"Authorization": f"Bearer {api_key}"},
            )
        if response.status_code == 200:
            data = response.json()
            models = [item.get("id", "") for item in data.get("data", []) if item.get("id")]
            return True, models, "Connected to the configured hosted AI provider."
        if response.status_code in {401, 403}:
            return False, [], f"Hosted AI provider rejected the backend API key (HTTP {response.status_code})."
        return False, [], f"Hosted AI provider returned HTTP {response.status_code}; deterministic fallback active."
    except httpx.TimeoutException:
        return False, [], "Hosted AI provider connection timed out; deterministic fallback active."
    except httpx.RequestError:
        return False, [], "Hosted AI provider is unreachable from the backend; deterministic fallback active."
    except (ValueError, KeyError, TypeError):
        return False, [], "Hosted AI provider returned an invalid models response."


def check_playwright_available() -> bool:
    try:
        import playwright  # noqa: F401
        return True
    except ImportError:
        return False


def get_tool_capabilities(runtime: Dict[str, Any]) -> Dict[str, Any]:
    provider = runtime["ai_provider"]
    if provider == "openai-compatible":
        if not runtime["ai_model"]:
            ai_ok, models = False, []
            ai_status = "AI_MODEL is not configured on the backend; deterministic fallback active."
        else:
            ai_ok, models, ai_status = check_openai_compatible_status(
                runtime["ai_base_url"], settings.ai_api_key
            )
        ollama_ok = False
    elif provider == "ollama":
        ollama_ok, models = check_ollama_status(runtime["ai_base_url"])
        ai_ok = ollama_ok
        ai_status = (
            f"Connected to Ollama at {runtime['ai_base_url']}."
            if ollama_ok
            else f"Ollama unavailable at {runtime['ai_base_url']}; deterministic fallback active."
        )
    else:
        ollama_ok, models, ai_ok = False, [], False
        ai_status = f"Unsupported AI_PROVIDER '{provider}'; deterministic fallback active."
    return {
        "ollama_available": ollama_ok,
        "available_models": models,
        "ai_provider": provider,
        "ai_model": runtime["ai_model"],
        "ai_available": ai_ok,
        "ai_status": ai_status,
        "semgrep_available": find_executable("semgrep") is not None,
        "bandit_available": find_executable("bandit") is not None,
        "playwright_available": check_playwright_available(),
    }
