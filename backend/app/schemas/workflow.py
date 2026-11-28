from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class WorkflowStartRequest(BaseModel):
    target_url: str = Field(..., min_length=4, max_length=1000)
    authorized: bool = Field(default=False)
    max_pages: int = Field(default=10, ge=1, le=25)
    safe_form_validation: bool = True
    enable_ai: bool = True


class WorkflowGraphNode(BaseModel):
    id: str
    label: str
    node_type: str  # start | page | form | api | warning
    url: str
    status_code: Optional[int] = None


class WorkflowGraphEdge(BaseModel):
    source: str
    target: str
    label: str
    suspicious: bool = False


class WorkflowObservation(BaseModel):
    page_url: str
    title: str
    links_count: int
    forms_count: int
    notes: List[str] = Field(default_factory=list)
    suspicious: bool = False


class WorkflowTestCase(BaseModel):
    id: str
    name: str
    steps: List[str]
    expected_safe_behavior: str
    observed_behavior: str
    status: str  # passed | warning


class WorkflowSessionResponse(BaseModel):
    id: str
    scan_id: Optional[str] = None
    target_url: str
    status: str
    pages_visited: int
    links_discovered: int
    forms_found: int
    suspicious_transitions: int
    is_demo: bool
    nodes: List[WorkflowGraphNode] = Field(default_factory=list)
    edges: List[WorkflowGraphEdge] = Field(default_factory=list)
    observations: List[WorkflowObservation] = Field(default_factory=list)
    test_cases: List[WorkflowTestCase] = Field(default_factory=list)
    error_message: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
