from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.finding import Finding
from app.schemas.finding import FindingResponse, FindingStatusUpdate

router = APIRouter(prefix="/api/findings", tags=["findings"])


@router.get("", response_model=List[FindingResponse])
def list_findings(
    severity: Optional[str] = None,
    status: Optional[str] = None,
    scan_id: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(Finding)
    if severity and severity.lower() != "all":
        query = query.filter(Finding.severity == severity)
    if status and status.lower() != "all":
        query = query.filter(Finding.status == status)
    if scan_id:
        query = query.filter(Finding.scan_id == scan_id)

    rows = query.order_by(Finding.created_at.desc()).limit(500).all()
    if search:
        q = search.strip().lower()
        rows = [
            r
            for r in rows
            if q in r.title.lower()
            or q in r.finding_code.lower()
            or q in r.file_or_endpoint.lower()
            or q in (r.cwe_id or "").lower()
            or q in r.description.lower()
        ]
    return rows


@router.get("/{finding_id}", response_model=FindingResponse)
def get_finding(finding_id: str, db: Session = Depends(get_db)):
    row = db.get(Finding, finding_id)
    if not row:
        raise HTTPException(status_code=404, detail="Finding not found.")
    return row


@router.patch("/{finding_id}/status", response_model=FindingResponse)
def update_finding_status(finding_id: str, payload: FindingStatusUpdate, db: Session = Depends(get_db)):
    row = db.get(Finding, finding_id)
    if not row:
        raise HTTPException(status_code=404, detail="Finding not found.")
    row.status = payload.status
    db.commit()
    db.refresh(row)
    return row
