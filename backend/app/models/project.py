import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, String, Text
from app.database import Base


class Project(Base):
    __tablename__ = "projects"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(200), nullable=False)
    source_type = Column(String(50), nullable=False)  # local_dir | zip_upload | url | demo
    target_path = Column(Text, nullable=True)
    target_url = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
