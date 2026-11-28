from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class FindingResponse(BaseModel):
    id: str
    finding_code: str
    scan_id: str
    title: str
    category: str
    severity: str
    confidence: str
    cwe_id: Optional[str] = None
    tool: str
    file_or_endpoint: str
    line_number: Optional[int] = None
    description: str
    evidence: str
    reproduction: str
    remediation: str
    fix_code_example: Optional[str] = None
    ai_explanation: Optional[str] = None
    status: str
    is_demo: bool
    created_at: datetime


class FindingStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(open|resolved|ignored|false_positive)$")
