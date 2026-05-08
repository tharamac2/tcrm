from datetime import date, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from decimal import Decimal
from typing import Optional
from app.core.database import get_db
from app.models.recurring_deal import RecurringDeal
from app.models.user import User
from app.api.deps import require_level, get_current_user

router = APIRouter(prefix="/recurring-deals", tags=["recurring-deals"])

FREQUENCIES = ["monthly", "quarterly", "semi_annual", "annual"]


def _next_billing(start: date, freq: str) -> date:
    if freq == "monthly":
        return start.replace(month=start.month % 12 + 1, year=start.year + (1 if start.month == 12 else 0))
    elif freq == "quarterly":
        return start + timedelta(days=91)
    elif freq == "semi_annual":
        return start + timedelta(days=182)
    else:
        return start.replace(year=start.year + 1)


class RecurringCreate(BaseModel):
    title: str
    lead_id: Optional[str] = None
    amount: Decimal
    currency: str = "INR"
    frequency: str
    start_date: date
    end_date: Optional[date] = None
    notes: Optional[str] = None


class RecurringUpdate(BaseModel):
    title: Optional[str] = None
    amount: Optional[Decimal] = None
    status: Optional[str] = None
    end_date: Optional[date] = None
    notes: Optional[str] = None


@router.get("")
async def list_recurring(current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    result = await db.execute(select(RecurringDeal).order_by(RecurringDeal.created_at.desc()))
    deals = result.scalars().all()
    total_mrr = sum(
        float(d.amount) / (1 if d.frequency == "monthly" else 3 if d.frequency == "quarterly" else 6 if d.frequency == "semi_annual" else 12)
        for d in deals if d.status == "active"
    )
    return {"items": [{c.name: getattr(d, c.name) for c in d.__table__.columns} for d in deals], "total_count": len(deals), "mrr": round(total_mrr, 2)}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_recurring(body: RecurringCreate, current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    next_bill = _next_billing(body.start_date, body.frequency)
    deal = RecurringDeal(**body.model_dump(), owner_id=current_user.id, next_billing=next_bill)
    db.add(deal)
    await db.commit()
    await db.refresh(deal)
    return {c.name: getattr(deal, c.name) for c in deal.__table__.columns}


@router.put("/{deal_id}")
async def update_recurring(deal_id: str, body: RecurringUpdate, current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    deal = await db.get(RecurringDeal, deal_id)
    if not deal:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Not found"})
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(deal, k, v)
    await db.commit()
    await db.refresh(deal)
    return {c.name: getattr(deal, c.name) for c in deal.__table__.columns}


@router.delete("/{deal_id}")
async def delete_recurring(deal_id: str, current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    deal = await db.get(RecurringDeal, deal_id)
    if not deal:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Not found"})
    deal.status = "cancelled"
    await db.commit()
    return {"message": "Cancelled"}
