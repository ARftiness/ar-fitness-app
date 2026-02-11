from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional
from uuid import UUID

from app.database import get_db
from app.models.events import Event
from app.models.predictions import Prediction

router = APIRouter()


@router.get("/events")
async def list_events(
    event_type: Optional[str] = None,
    state: Optional[str] = None,
    status: Optional[str] = Query(default="active"),
    min_severity: Optional[float] = None,
    limit: int = Query(default=50, le=200),
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    query = select(Event).order_by(Event.ingested_at.desc())

    if event_type:
        query = query.where(Event.event_type == event_type)
    if state:
        query = query.where(Event.state == state)
    if status:
        query = query.where(Event.status == status)
    if min_severity is not None:
        query = query.where(Event.severity >= min_severity)

    query = query.offset(offset).limit(limit)
    result = await db.execute(query)
    events = result.scalars().all()

    count_query = select(func.count(Event.id))
    if status:
        count_query = count_query.where(Event.status == status)
    total = (await db.execute(count_query)).scalar()

    return {
        "data": [_event_to_dict(e) for e in events],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/events/{event_id}")
async def get_event(event_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Event).where(Event.id == event_id))
    event = result.scalar_one_or_none()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return _event_to_dict(event)


@router.get("/events/{event_id}/predictions")
async def get_event_predictions(event_id: UUID, db: AsyncSession = Depends(get_db)):
    # Verify event exists
    result = await db.execute(select(Event).where(Event.id == event_id))
    event = result.scalar_one_or_none()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    pred_result = await db.execute(
        select(Prediction)
        .where(Prediction.triggered_by_event == event_id)
        .order_by(Prediction.confidence.desc())
    )
    predictions = pred_result.scalars().all()

    return {
        "event_id": str(event_id),
        "predictions": [
            {
                "id": str(p.id),
                "predicted_service": p.predicted_service,
                "predicted_naics": p.predicted_naics,
                "predicted_post_date": p.predicted_post_date.isoformat() if p.predicted_post_date else None,
                "predicted_value_low": float(p.predicted_value_low) if p.predicted_value_low else None,
                "predicted_value_high": float(p.predicted_value_high) if p.predicted_value_high else None,
                "confidence": p.confidence,
                "status": p.status,
                "created_at": p.created_at.isoformat() if p.created_at else None,
            }
            for p in predictions
        ],
    }


def _event_to_dict(event: Event) -> dict:
    return {
        "id": str(event.id),
        "source": event.source,
        "event_type": event.event_type,
        "title": event.title,
        "severity": event.severity,
        "lat": event.lat,
        "lon": event.lon,
        "state": event.state,
        "county": event.county,
        "fema_region": event.fema_region,
        "declared_at": event.declared_at.isoformat() if event.declared_at else None,
        "ingested_at": event.ingested_at.isoformat() if event.ingested_at else None,
        "status": event.status,
        "estimated_affected": event.estimated_affected,
        "fema_declaration_id": event.fema_declaration_id,
    }
