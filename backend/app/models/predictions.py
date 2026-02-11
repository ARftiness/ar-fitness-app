import uuid
from datetime import datetime
from sqlalchemy import Column, Text, Float, DateTime, Numeric, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from app.database import Base


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    triggered_by_event = Column(UUID(as_uuid=True), ForeignKey("events.id"))
    predicted_service = Column(Text)
    predicted_naics = Column(Text)
    predicted_post_date = Column(DateTime(timezone=True))
    predicted_value_low = Column(Numeric)
    predicted_value_high = Column(Numeric)
    confidence = Column(Float)
    historical_analog_ids = Column(ARRAY(UUID(as_uuid=True)))
    status = Column(Text, default="pending")
    actual_contract_id = Column(UUID(as_uuid=True), ForeignKey("contracts.id"))
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
