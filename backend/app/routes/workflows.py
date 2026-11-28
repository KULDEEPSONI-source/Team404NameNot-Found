from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.workflow import WorkflowSession
from app.schemas.workflow import WorkflowSessionResponse, WorkflowStartRequest
from app.security.target_allowlist import TargetValidationError
from app.services.playwright_service import playwright_workflow_service

router = APIRouter(prefix="/api/workflows", tags=["workflows"])


@router.post("/start", response_model=WorkflowSessionResponse)
def start_workflow(req: WorkflowStartRequest, db: Session = Depends(get_db)):
    try:
        return playwright_workflow_service.run_workflow(db, req)
    except TargetValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("", response_model=List[WorkflowSessionResponse])
def list_workflows(db: Session = Depends(get_db)):
    rows = db.query(WorkflowSession).order_by(WorkflowSession.created_at.desc()).limit(20).all()
    return [playwright_workflow_service.to_response(w) for w in rows]


@router.get("/{workflow_id}", response_model=WorkflowSessionResponse)
def get_workflow(workflow_id: str, db: Session = Depends(get_db)):
    wf = db.get(WorkflowSession, workflow_id)
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow session not found.")
    return playwright_workflow_service.to_response(wf)
