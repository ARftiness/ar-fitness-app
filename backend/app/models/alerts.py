import uuid
from datetime import datetime
from sqlalchemy import Column, Text, Float, Boolean, DateTime
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from app.database import Base


class AlertRule(Base):
    __tablename__ = "alert_rules"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(Text, nullable=False)
    event_types = Column(ARRAY(Text))
    min_severity = Column(Float)
    states = Column(ARRAY(Text))
    naics_codes = Column(ARRAY(Text))
    active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
