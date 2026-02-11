from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional
from uuid import UUID

from app.database import get_db
from app.models.predictions import Prediction

router = APIRouter()


@router.get("/predictions")
async def list_predictions(
    status: Optional[str] = Query(default="pending"),
    limit: int = Query(default=50, le=200),
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    query = select(Prediction).order_by(Prediction.created_at.desc())

    if status:
        query = query.where(Prediction.status == status)

    query = query.offset(offset).limit(limit)
    result = await db.execute(query)
    predictions = result.scalars().all()

    count_query = select(func.count(Prediction.id))
    if status:
        count_query = count_query.where(Prediction.status == status)
    total = (await db.execute(count_query)).scalar()

    return {
        "data": [_prediction_to_dict(p) for p in predictions],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/predictions/{prediction_id}")
async def get_prediction(prediction_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Prediction).where(Prediction.id == prediction_id)
    )
    prediction = result.scalar_one_or_none()
    if not prediction:
        raise HTTPException(status_code=404, detail="Prediction not found")
    return _prediction_to_dict(prediction)


def _prediction_to_dict(prediction: Prediction) -> dict:
    return {
        "id": str(prediction.id),
        "triggered_by_event": str(prediction.triggered_by_event) if prediction.triggered_by_event else None,
        "predicted_service": prediction.predicted_service,
        "predicted_naics": prediction.predicted_naics,
        "predicted_post_date": prediction.predicted_post_date.isoformat() if prediction.predicted_post_date else None,
        "predicted_value_low": float(prediction.predicted_value_low) if prediction.predicted_value_low else None,
        "predicted_value_high": float(prediction.predicted_value_high) if prediction.predicted_value_high else None,
        "confidence": prediction.confidence,
        "status": prediction.status,
        "historical_analog_ids": [str(aid) for aid in prediction.historical_analog_ids] if prediction.historical_analog_ids else [],
        "created_at": prediction.created_at.isoformat() if prediction.created_at else None,
    }
