import uuid
from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from app.database import Base


class WorkflowSession(Base):
    __tablename__ = "workflow_sessions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    scan_id = Column(String(36), ForeignKey("scans.id"), nullable=True)
    target_url = Column(Text, nullable=False)
    status = Column(String(32), default="running", nullable=False)
    pages_visited = Column(Integer, default=0, nullable=False)
    links_discovered = Column(Integer, default=0, nullable=False)
    forms_found = Column(Integer, default=0, nullable=False)
    suspicious_transitions = Column(Integer, default=0, nullable=False)
    is_demo = Column(Boolean, default=False, nullable=False)
    graph_json = Column(Text, nullable=True)
    observations_json = Column(Text, nullable=True)
    test_cases_json = Column(Text, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    completed_at = Column(DateTime, nullable=True)

    scan = relationship("Scan", back_populates="workflows")
