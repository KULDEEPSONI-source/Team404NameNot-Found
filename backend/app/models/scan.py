import uuid
from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from app.database import Base


class Scan(Base):
    __tablename__ = "scans"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id = Column(String(36), ForeignKey("projects.id"), nullable=True)
    scan_type = Column(String(50), nullable=False)  # code | api | workflow | demo | full
    target = Column(Text, nullable=False)
    status = Column(String(32), default="queued", nullable=False)  # queued | running | analysing | completed | partial | stopped | failed
    progress = Column(Integer, default=0, nullable=False)
    current_stage = Column(String(120), default="Initializing", nullable=False)
    files_scanned = Column(Integer, default=0, nullable=False)
    endpoints_discovered = Column(Integer, default=0, nullable=False)
    security_score = Column(Float, default=100.0, nullable=False)
    ai_enriched = Column(Boolean, default=False, nullable=False)
    ai_model = Column(String(100), nullable=True)
    is_demo = Column(Boolean, default=False, nullable=False)
    config_json = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    findings = relationship("Finding", back_populates="scan", cascade="all, delete-orphan")
    workflows = relationship("WorkflowSession", back_populates="scan", cascade="all, delete-orphan")
