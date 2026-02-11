import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text, DateTime, Numeric
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.database import Base


class Contract(Base):
    __tablename__ = "contracts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_id = Column(Text, unique=True)
    title = Column(Text, nullable=False)
    description = Column(Text)
    agency = Column(Text)
    office = Column(Text)
    naics_code = Column(Text)
    solicitation_number = Column(Text)
    response_deadline = Column(DateTime(timezone=True))
    place_of_performance = Column(Text)
    state = Column(String(2))
    set_aside_type = Column(Text)
    estimated_value = Column(Numeric)
    award_amount = Column(Numeric)
    awardee = Column(Text)
    status = Column(Text)
    posted_at = Column(DateTime(timezone=True))
    ingested_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    raw_data = Column(JSONB)
