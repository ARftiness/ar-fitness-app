from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from uuid import UUID

from app.database import get_db
from app.models.alerts import AlertRule

router = APIRouter()


class AlertRuleCreate(BaseModel):
    name: str
    event_types: Optional[list[str]] = None
    min_severity: Optional[float] = None
    states: Optional[list[str]] = None
    naics_codes: Optional[list[str]] = None


@router.get("/alerts")
async def list_alerts(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(AlertRule).where(AlertRule.active == True).order_by(AlertRule.created_at.desc())
    )
    alerts = result.scalars().all()
    return {
        "data": [
            {
                "id": str(a.id),
                "name": a.name,
                "event_types": a.event_types,
                "min_severity": a.min_severity,
                "states": a.states,
                "naics_codes": a.naics_codes,
                "active": a.active,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in alerts
        ]
    }


@router.post("/alerts")
async def create_alert(alert: AlertRuleCreate, db: AsyncSession = Depends(get_db)):
    new_alert = AlertRule(
        name=alert.name,
        event_types=alert.event_types,
        min_severity=alert.min_severity,
        states=alert.states,
        naics_codes=alert.naics_codes,
    )
    db.add(new_alert)
    await db.commit()
    await db.refresh(new_alert)
    return {
        "id": str(new_alert.id),
        "name": new_alert.name,
        "event_types": new_alert.event_types,
        "min_severity": new_alert.min_severity,
        "states": new_alert.states,
        "naics_codes": new_alert.naics_codes,
        "active": new_alert.active,
    }
