from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ScanCreateRequest(BaseModel):
    scan_type: str = Field(default="code", pattern="^(code|api|workflow|demo|full)$")
    target: str = Field(..., min_length=1, max_length=1000)
    project_name: Optional[str] = Field(default=None, max_length=200)
    authorized: bool = Field(default=False)
    enable_semgrep: bool = True
    enable_bandit: bool = True
    enable_ai: bool = True


class ScanSummaryResponse(BaseModel):
    id: str
    scan_type: str
    target: str
    status: str
    progress: int
    current_stage: str
    files_scanned: int
    endpoints_discovered: int
    security_score: float
    ai_enriched: bool
    ai_model: Optional[str] = None
    is_demo: bool
    findings_count: int = 0
    critical_count: int = 0
    high_count: int = 0
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class ScanDetailResponse(ScanSummaryResponse):
    summary: Optional[str] = None
    error_message: Optional[str] = None
    config: Dict[str, Any] = Field(default_factory=dict)
    severity_breakdown: Dict[str, int] = Field(default_factory=dict)


class LocalDirectoryInspectRequest(BaseModel):
    path: str = Field(..., min_length=1, max_length=1000)


class ScannedFileInfo(BaseModel):
    relative_path: str
    extension: str
    size_bytes: int


class LocalDirectoryInspectResponse(BaseModel):
    resolved_path: str
    total_files: int
    files: List[ScannedFileInfo]
