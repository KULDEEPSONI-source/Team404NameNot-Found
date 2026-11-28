import json
from pathlib import Path
from typing import List
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session
from app.config import DEMO_TARGET_DIR
from app.database import get_db
from app.models.finding import Finding
from app.models.scan import Scan
from app.schemas.scan import (
    LocalDirectoryInspectRequest,
    LocalDirectoryInspectResponse,
    ScanCreateRequest,
    ScanDetailResponse,
    ScanSummaryResponse,
    ScannedFileInfo,
)
from app.security.file_validation import (
    FileValidationError,
    list_scannable_files,
    validate_and_extract_zip,
    validate_local_directory,
)
from app.services.scan_service import scan_orchestrator

router = APIRouter(prefix="/api", tags=["scanner"])


def _to_scan_summary(db: Session, scan: Scan) -> ScanSummaryResponse:
    findings = db.query(Finding).filter(Finding.scan_id == scan.id).all()
    return ScanSummaryResponse(
        id=scan.id,
        scan_type=scan.scan_type,
        target=scan.target,
        status=scan.status,
        progress=scan.progress,
        current_stage=scan.current_stage,
        files_scanned=scan.files_scanned,
        endpoints_discovered=scan.endpoints_discovered,
        security_score=scan.security_score,
        ai_enriched=scan.ai_enriched,
        ai_model=scan.ai_model,
        is_demo=scan.is_demo,
        findings_count=len(findings),
        critical_count=sum(1 for f in findings if f.severity == "Critical"),
        high_count=sum(1 for f in findings if f.severity == "High"),
        created_at=scan.created_at,
        started_at=scan.started_at,
        completed_at=scan.completed_at,
    )


@router.post("/scans/inspect-directory", response_model=LocalDirectoryInspectResponse)
def inspect_local_directory(req: LocalDirectoryInspectRequest):
    try:
        resolved = validate_local_directory(req.path)
    except FileValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    files = list_scannable_files(resolved, max_files=200)
    items = []
    for f in files:
        try:
            rel = str(f.resolve().relative_to(resolved)).replace("\\", "/")
            size = f.stat().st_size
        except OSError:
            continue
        items.append(ScannedFileInfo(relative_path=rel, extension=f.suffix or "none", size_bytes=size))

    return LocalDirectoryInspectResponse(
        resolved_path=str(resolved),
        total_files=len(items),
        files=items,
    )


@router.post("/scans", response_model=ScanSummaryResponse)
def start_scan(req: ScanCreateRequest, db: Session = Depends(get_db)):
    if req.scan_type == "demo":
        if not DEMO_TARGET_DIR.exists():
            raise HTTPException(status_code=500, detail="Built-in demo target directory is missing.")
        scan = scan_orchestrator.create_and_start_code_scan(
            db,
            target_dir=DEMO_TARGET_DIR,
            display_target="Built-in Demo Vulnerable App (backend/demo_target)",
            project_name="BugHunter Demo App",
            scan_type="demo",
            is_demo=True,
            enable_semgrep=req.enable_semgrep,
            enable_bandit=req.enable_bandit,
            enable_ai=req.enable_ai,
        )
        return _to_scan_summary(db, scan)

    if not req.authorized:
        raise HTTPException(
            status_code=400,
            detail="Explicit operator authorization is required to run a security scan.",
        )

    try:
        resolved = validate_local_directory(req.target)
    except FileValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    scan = scan_orchestrator.create_and_start_code_scan(
        db,
        target_dir=resolved,
        display_target=str(resolved),
        project_name=req.project_name or resolved.name,
        scan_type="code",
        is_demo=False,
        enable_semgrep=req.enable_semgrep,
        enable_bandit=req.enable_bandit,
        enable_ai=req.enable_ai,
    )
    return _to_scan_summary(db, scan)


@router.post("/scans/upload-zip", response_model=ScanSummaryResponse)
async def upload_zip_and_scan(
    file: UploadFile = File(...),
    authorized: bool = Form(default=False),
    enable_semgrep: bool = Form(default=True),
    enable_bandit: bool = Form(default=True),
    enable_ai: bool = Form(default=True),
    db: Session = Depends(get_db),
):
    if not authorized:
        raise HTTPException(
            status_code=400,
            detail="Explicit operator authorization is required before uploading source code.",
        )

    raw_bytes = await file.read()
    try:
        extracted_dir = validate_and_extract_zip(raw_bytes, file.filename or "upload.zip")
    except FileValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    scan = scan_orchestrator.create_and_start_code_scan(
        db,
        target_dir=extracted_dir,
        display_target=f"ZIP: {file.filename}",
        project_name=file.filename or "ZIP Upload",
        scan_type="code",
        is_demo=False,
        cleanup_temp_root=extracted_dir.parent,
        enable_semgrep=enable_semgrep,
        enable_bandit=enable_bandit,
        enable_ai=enable_ai,
    )
    return _to_scan_summary(db, scan)


@router.get("/scans", response_model=List[ScanSummaryResponse])
def list_scans(limit: int = 30, db: Session = Depends(get_db)):
    rows = db.query(Scan).order_by(Scan.created_at.desc()).limit(min(limit, 100)).all()
    return [_to_scan_summary(db, s) for s in rows]


@router.get("/scans/{scan_id}", response_model=ScanDetailResponse)
def get_scan(scan_id: str, db: Session = Depends(get_db)):
    scan = db.get(Scan, scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found.")
    findings = db.query(Finding).filter(Finding.scan_id == scan.id).all()
    breakdown = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0, "Informational": 0}
    for f in findings:
        breakdown[f.severity] = breakdown.get(f.severity, 0) + 1

    cfg = {}
    if scan.config_json:
        try:
            cfg = json.loads(scan.config_json)
        except json.JSONDecodeError:
            cfg = {}

    summary_obj = _to_scan_summary(db, scan)
    return ScanDetailResponse(
        **summary_obj.model_dump(),
        summary=scan.summary,
        error_message=scan.error_message,
        config=cfg,
        severity_breakdown=breakdown,
    )


@router.post("/scans/{scan_id}/stop", response_model=ScanSummaryResponse)
def stop_scan(scan_id: str, db: Session = Depends(get_db)):
    scan = scan_orchestrator.stop_scan(db, scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found.")
    return _to_scan_summary(db, scan)
