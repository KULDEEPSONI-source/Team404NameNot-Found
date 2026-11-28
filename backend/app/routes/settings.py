from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.settings import SettingsPayload, SettingsResponse
from app.security.target_allowlist import TargetValidationError
from app.services.settings_service import get_runtime_settings, get_tool_capabilities, save_runtime_settings

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("", response_model=SettingsResponse)
def read_settings(db: Session = Depends(get_db)):
    runtime = get_runtime_settings(db)
    caps = get_tool_capabilities(runtime["ollama_base_url"])
    return SettingsResponse(**runtime, **caps)


@router.put("", response_model=SettingsResponse)
def update_settings(payload: SettingsPayload, db: Session = Depends(get_db)):
    try:
        updated = save_runtime_settings(db, payload.model_dump())
    except TargetValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    caps = get_tool_capabilities(updated["ollama_base_url"])
    return SettingsResponse(**updated, **caps)
