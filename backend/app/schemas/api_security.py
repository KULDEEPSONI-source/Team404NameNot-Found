from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ApiDiscoverRequest(BaseModel):
    target_url: str = Field(..., min_length=4, max_length=1000)
    authorized: bool = Field(default=False)
    openapi_url: Optional[str] = None
    candidate_paths: List[str] = Field(default_factory=list)
    test_account_header: Optional[str] = None
    test_account_token: Optional[str] = None
    run_safe_input_checks: bool = True
    enable_ai: bool = True


class EndpointCheckResult(BaseModel):
    url: str
    path: str
    method: str
    status_code: int
    content_type: Optional[str] = None
    response_time_ms: float
    missing_security_headers: List[str] = Field(default_factory=list)
    present_security_headers: Dict[str, str] = Field(default_factory=dict)
    auth_required_observed: Optional[bool] = None
    input_validation_notes: List[str] = Field(default_factory=list)
    findings_created: int = 0


class ApiDiscoverResponse(BaseModel):
    scan_id: str
    target_url: str
    endpoints_discovered: int
    endpoints: List[EndpointCheckResult]
    findings_count: int
    summary: str
