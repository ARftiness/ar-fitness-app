from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from typing import Optional
from uuid import UUID

from app.database import get_db
from app.models.contracts import Contract

router = APIRouter()


@router.get("/contracts")
async def list_contracts(
    naics_code: Optional[str] = None,
    state: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = Query(default=50, le=200),
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    query = select(Contract).order_by(Contract.posted_at.desc().nullslast())

    if naics_code:
        query = query.where(Contract.naics_code == naics_code)
    if state:
        query = query.where(Contract.state == state)
    if status:
        query = query.where(Contract.status == status)

    query = query.offset(offset).limit(limit)
    result = await db.execute(query)
    contracts = result.scalars().all()

    count_query = select(func.count(Contract.id))
    total = (await db.execute(count_query)).scalar()

    return {
        "data": [_contract_to_dict(c) for c in contracts],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/contracts/search")
async def search_contracts(
    q: str = Query(..., min_length=2),
    limit: int = Query(default=20, le=100),
    db: AsyncSession = Depends(get_db),
):
    pattern = f"%{q}%"
    query = (
        select(Contract)
        .where(
            or_(
                Contract.title.ilike(pattern),
                Contract.description.ilike(pattern),
                Contract.agency.ilike(pattern),
            )
        )
        .order_by(Contract.posted_at.desc().nullslast())
        .limit(limit)
    )
    result = await db.execute(query)
    contracts = result.scalars().all()
    return {"data": [_contract_to_dict(c) for c in contracts], "query": q}


@router.get("/contracts/{contract_id}")
async def get_contract(contract_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Contract).where(Contract.id == contract_id))
    contract = result.scalar_one_or_none()
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found")
    return _contract_to_dict(contract)


def _contract_to_dict(contract: Contract) -> dict:
    return {
        "id": str(contract.id),
        "source_id": contract.source_id,
        "title": contract.title,
        "description": contract.description,
        "agency": contract.agency,
        "office": contract.office,
        "naics_code": contract.naics_code,
        "solicitation_number": contract.solicitation_number,
        "response_deadline": contract.response_deadline.isoformat() if contract.response_deadline else None,
        "place_of_performance": contract.place_of_performance,
        "state": contract.state,
        "set_aside_type": contract.set_aside_type,
        "estimated_value": float(contract.estimated_value) if contract.estimated_value else None,
        "award_amount": float(contract.award_amount) if contract.award_amount else None,
        "awardee": contract.awardee,
        "status": contract.status,
        "posted_at": contract.posted_at.isoformat() if contract.posted_at else None,
    }
