from datetime import datetime
from sqlalchemy import Column, Integer, Float, Text, DateTime
from sqlalchemy.dialects.postgresql import JSONB
from app.database import Base


class MobilizationIndex(Base):
    __tablename__ = "mobilization_index"

    id = Column(Integer, primary_key=True, autoincrement=True)
    score = Column(Float, nullable=False)
    label = Column(Text, nullable=False)
    active_events = Column(Integer)
    cumulative_severity = Column(Float)
    geographic_spread = Column(Float)
    computed_at = Column(DateTime(timezone=True), default=datetime.utcnow, primary_key=True)
    inputs = Column(JSONB)
