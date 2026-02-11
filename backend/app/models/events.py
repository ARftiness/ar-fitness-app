import uuid
from datetime import datetime
from sqlalchemy import Column, String, Float, Integer, Text, DateTime, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB
from geoalchemy2 import Geometry
from app.database import Base


class Event(Base):
    __tablename__ = "events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source = Column(Text, nullable=False)
    event_type = Column(Text, nullable=False)
    title = Column(Text, nullable=False)
    severity = Column(Float, nullable=False)
    lat = Column(Float)
    lon = Column(Float)
    state = Column(String(2))
    county = Column(Text)
    fema_region = Column(Integer)
    geo_polygon = Column(Geometry("POLYGON", srid=4326))
    declared_at = Column(DateTime(timezone=True))
    ingested_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    status = Column(Text, default="active")
    estimated_affected = Column(Integer)
    fema_declaration_id = Column(Text)
    raw_data = Column(JSONB)

    __table_args__ = (
        CheckConstraint("severity >= 0 AND severity <= 10", name="valid_severity"),
    )
