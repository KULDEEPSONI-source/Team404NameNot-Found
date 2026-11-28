import uuid
from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from app.database import Base


class Finding(Base):
    __tablename__ = "findings"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    finding_code = Column(String(24), nullable=False, index=True)
    scan_id = Column(String(36), ForeignKey("scans.id"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    category = Column(String(100), nullable=False)
    severity = Column(String(32), nullable=False, index=True)  # Critical | High | Medium | Low | Informational
    confidence = Column(String(32), nullable=False)  # High | Medium | Low
    cwe_id = Column(String(32), nullable=True)
    tool = Column(String(64), nullable=False)
    file_or_endpoint = Column(Text, nullable=False)
    line_number = Column(Integer, nullable=True)
    description = Column(Text, nullable=False)
    evidence = Column(Text, nullable=False)
    reproduction = Column(Text, nullable=False)
    remediation = Column(Text, nullable=False)
    fix_code_example = Column(Text, nullable=True)
    ai_explanation = Column(Text, nullable=True)
    status = Column(String(32), default="open", nullable=False, index=True)  # open | resolved | ignored | false_positive
    is_demo = Column(Boolean, default=False, nullable=False)
    fingerprint = Column(String(128), nullable=False, index=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    scan = relationship("Scan", back_populates="findings")
