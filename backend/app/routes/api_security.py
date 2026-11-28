from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.api_security import ApiDiscoverRequest, ApiDiscoverResponse
from app.security.target_allowlist import TargetValidationError
from app.services.endpoint_discovery import endpoint_discovery_service

router = APIRouter(prefix="/api/api-security", tags=["api-security"])


@router.post("/discover", response_model=ApiDiscoverResponse)
def discover_api_endpoints(req: ApiDiscoverRequest, db: Session = Depends(get_db)):
    try:
        return endpoint_discovery_service.discover_and_assess(db, req)
    except TargetValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
