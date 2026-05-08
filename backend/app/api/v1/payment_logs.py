from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from decimal import Decimal
from typing import Optional
from app.core.database import get_db
from app.models.payment_log import PaymentLog
from app.models.deal import Deal
from app.models.user import User
from app.api.deps import require_level, get_current_user

router = APIRouter(prefix="/payment-logs", tags=["payment-logs"])

GATEWAYS = ["razorpay", "stripe", "manual", "bank_transfer", "upi", "cheque", "cash"]


class PaymentCreate(BaseModel):
    deal_id: str
    gateway: str
    gateway_payment_id: Optional[str] = None
    amount: Decimal
    currency: str = "INR"
    status: str = "captured"
    payment_method: Optional[str] = None
    notes: Optional[str] = None
    paid_at: Optional[datetime] = None


@router.get("")
async def list_payments(
    deal_id: str = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    q = select(PaymentLog)
    if deal_id:
        q = q.where(PaymentLog.deal_id == deal_id)
    total = (await db.execute(select(func.count()).select_from(q.subquery()))).scalar_one()
    result = await db.execute(q.order_by(PaymentLog.paid_at.desc()).offset((page - 1) * limit).limit(limit))
    logs = result.scalars().all()
    items = []
    for l in logs:
        d = {c.name: getattr(l, c.name) for c in l.__table__.columns}
        deal = await db.get(Deal, l.deal_id)
        d["deal_title"] = deal.title if deal else "Unknown"
        items.append(d)
    return {"items": items, "total_count": total, "has_next": (page * limit) < total}


@router.post("", status_code=status.HTTP_201_CREATED)
async def record_payment(body: PaymentCreate, current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    deal = await db.get(Deal, body.deal_id)
    if not deal or deal.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Deal not found"})
    paid_at = body.paid_at or datetime.now(timezone.utc)
    log = PaymentLog(**{k: v for k, v in body.model_dump().items() if k != "paid_at"}, paid_at=paid_at, recorded_by=current_user.id)
    db.add(log)
    deal.amount_received = (deal.amount_received or Decimal("0")) + body.amount
    if deal.amount_received >= deal.value:
        deal.payment_status = "paid"
    elif deal.amount_received > 0:
        deal.payment_status = "partial"
    await db.commit()
    await db.refresh(log)
    return {c.name: getattr(log, c.name) for c in log.__table__.columns}


@router.get("/summary")
async def payment_summary(current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    total = (await db.execute(select(func.sum(PaymentLog.amount)).where(PaymentLog.status == "captured"))).scalar_one() or Decimal("0")
    by_gateway = await db.execute(
        select(PaymentLog.gateway, func.sum(PaymentLog.amount)).where(PaymentLog.status == "captured").group_by(PaymentLog.gateway)
    )
    by_method = await db.execute(
        select(PaymentLog.payment_method, func.count(PaymentLog.id)).group_by(PaymentLog.payment_method)
    )
    return {"total_collected": float(total), "by_gateway": {g: float(a or 0) for g, a in by_gateway.all()}, "by_method": {m or "unknown": cnt for m, cnt in by_method.all()}}
