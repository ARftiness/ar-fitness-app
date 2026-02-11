from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional

from app.database import get_db
from app.models.mobilization import MobilizationIndex
from app.models.events import Event
from app.models.predictions import Prediction
from app.models.contracts import Contract

router = APIRouter()


@router.get("/mobilization-index")
async def get_mobilization_index(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(MobilizationIndex).order_by(MobilizationIndex.computed_at.desc()).limit(1)
    )
    current = result.scalar_one_or_none()

    # Get history (last 30 entries)
    history_result = await db.execute(
        select(MobilizationIndex)
        .order_by(MobilizationIndex.computed_at.desc())
        .limit(30)
    )
    history = history_result.scalars().all()

    if not current:
        return {
            "current": {"score": 0, "label": "MINIMAL", "active_events": 0},
            "history": [],
        }

    return {
        "current": {
            "score": current.score,
            "label": current.label,
            "active_events": current.active_events,
            "cumulative_severity": current.cumulative_severity,
            "geographic_spread": current.geographic_spread,
            "computed_at": current.computed_at.isoformat() if current.computed_at else None,
            "inputs": current.inputs,
        },
        "history": [
            {
                "score": h.score,
                "label": h.label,
                "computed_at": h.computed_at.isoformat() if h.computed_at else None,
            }
            for h in reversed(list(history))
        ],
    }


@router.get("/competitors")
async def get_competitors(
    naics_code: Optional[str] = None,
    state: Optional[str] = None,
    limit: int = Query(default=20, le=100),
    db: AsyncSession = Depends(get_db),
):
    query = (
        select(
            Contract.awardee,
            func.count(Contract.id).label("award_count"),
            func.sum(Contract.award_amount).label("total_value"),
        )
        .where(Contract.awardee.isnot(None))
        .group_by(Contract.awardee)
        .order_by(func.count(Contract.id).desc())
    )

    if naics_code:
        query = query.where(Contract.naics_code == naics_code)
    if state:
        query = query.where(Contract.state == state)

    query = query.limit(limit)
    result = await db.execute(query)
    rows = result.all()

    return {
        "data": [
            {
                "name": row.awardee,
                "award_count": row.award_count,
                "total_value": float(row.total_value) if row.total_value else 0,
            }
            for row in rows
        ]
    }


@router.get("/dashboard")
async def get_dashboard(db: AsyncSession = Depends(get_db)):
    # Active events count and list
    events_result = await db.execute(
        select(Event)
        .where(Event.status == "active")
        .order_by(Event.severity.desc())
        .limit(20)
    )
    active_events = events_result.scalars().all()

    # Active event count
    count_result = await db.execute(
        select(func.count(Event.id)).where(Event.status == "active")
    )
    event_count = count_result.scalar()

    # Latest predictions
    pred_result = await db.execute(
        select(Prediction)
        .where(Prediction.status == "pending")
        .order_by(Prediction.confidence.desc())
        .limit(10)
    )
    predictions = pred_result.scalars().all()

    # Recent contracts
    contract_result = await db.execute(
        select(Contract)
        .order_by(Contract.posted_at.desc().nullslast())
        .limit(10)
    )
    contracts = contract_result.scalars().all()

    # Mobilization index
    mob_result = await db.execute(
        select(MobilizationIndex).order_by(MobilizationIndex.computed_at.desc()).limit(1)
    )
    mob = mob_result.scalar_one_or_none()

    return {
        "mobilization_index": {
            "score": mob.score if mob else 0,
            "label": mob.label if mob else "MINIMAL",
            "active_events": mob.active_events if mob else 0,
        },
        "active_events": {
            "count": event_count,
            "data": [
                {
                    "id": str(e.id),
                    "source": e.source,
                    "event_type": e.event_type,
                    "title": e.title,
                    "severity": e.severity,
                    "lat": e.lat,
                    "lon": e.lon,
                    "state": e.state,
                    "status": e.status,
                    "declared_at": e.declared_at.isoformat() if e.declared_at else None,
                }
                for e in active_events
            ],
        },
        "predictions": [
            {
                "id": str(p.id),
                "predicted_service": p.predicted_service,
                "predicted_naics": p.predicted_naics,
                "confidence": p.confidence,
                "predicted_value_low": float(p.predicted_value_low) if p.predicted_value_low else None,
                "predicted_value_high": float(p.predicted_value_high) if p.predicted_value_high else None,
                "predicted_post_date": p.predicted_post_date.isoformat() if p.predicted_post_date else None,
            }
            for p in predictions
        ],
        "recent_contracts": [
            {
                "id": str(c.id),
                "title": c.title,
                "agency": c.agency,
                "naics_code": c.naics_code,
                "state": c.state,
                "estimated_value": float(c.estimated_value) if c.estimated_value else None,
                "posted_at": c.posted_at.isoformat() if c.posted_at else None,
            }
            for c in contracts
        ],
    }
