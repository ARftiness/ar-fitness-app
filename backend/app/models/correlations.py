import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text, Float, Integer, DateTime, Numeric
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base


class HistoricalCorrelation(Base):
    __tablename__ = "historical_correlations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_type = Column(Text, nullable=False)
    event_severity_min = Column(Float)
    event_severity_max = Column(Float)
    state = Column(String(2))
    fema_region = Column(Integer)
    naics_code = Column(Text)
    service_category = Column(Text)
    avg_days_to_solicitation = Column(Float)
    median_contract_value = Column(Numeric)
    contract_count = Column(Integer)
    quarter = Column(Integer)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
