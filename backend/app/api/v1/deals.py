from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from decimal import Decimal
from datetime import date
from app.core.database import get_db
from app.models.deal import Deal
from app.models.user import User
from app.schemas.deal import (
    DealCreate, DealUpdate, DealStageUpdate, DealPaymentUpdate,
    DealOut, DealListResponse, PipelineSummary, RevenueMetrics,
)
from app.api.deps import get_current_user, require_level
from app.services.notification_service import write_activity

router = APIRouter(prefix="/deals", tags=["deals"])

DEAL_STAGES = ["enquiry", "quotation", "negotiation", "order_confirmed", "invoiced", "payment_received", "closed_lost"]


def _require_accounts_or_level3(current_user: User) -> bool:
    return current_user.hierarchy_level >= 2


@router.get("", response_model=DealListResponse)
async def list_deals(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    stage: str = Query(None),
    payment_status: str = Query(None),
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> DealListResponse:
    q = select(Deal).where(Deal.is_deleted == 0)
    if stage:
        q = q.where(Deal.stage == stage)
    if payment_status:
        q = q.where(Deal.payment_status == payment_status)
    total = (await db.execute(select(func.count()).select_from(q.subquery()))).scalar_one()
    result = await db.execute(q.order_by(Deal.created_at.desc()).offset((page - 1) * limit).limit(limit))
    deals = result.scalars().all()
    items = []
    for deal in deals:
        d = {col.name: getattr(deal, col.name) for col in deal.__table__.columns}
        d["owner_name"] = None
        if deal.owner_id:
            u = await db.get(User, deal.owner_id)
            if u:
                d["owner_name"] = u.full_name
        items.append(DealOut(**d))
    return DealListResponse(items=items, total_count=total, has_next=(page * limit) < total)


@router.post("", response_model=DealOut, status_code=status.HTTP_201_CREATED)
async def create_deal(
    body: DealCreate,
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> DealOut:
    deal = Deal(**body.model_dump())
    if not deal.owner_id:
        deal.owner_id = current_user.id
    db.add(deal)
    await db.flush()
    await write_activity(db, current_user.id, "deal.create", "deal", deal.id, {"title": deal.title})
    await db.commit()
    await db.refresh(deal)
    d = {col.name: getattr(deal, col.name) for col in deal.__table__.columns}
    d["owner_name"] = None
    return DealOut(**d)


@router.get("/pipeline")
async def get_pipeline(
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(
        select(Deal.stage, func.count(Deal.id), func.sum(Deal.value))
        .where(Deal.is_deleted == 0)
        .group_by(Deal.stage)
    )
    rows = result.all()
    stages = []
    for stage, count, total_val in rows:
        stages.append({"stage": stage, "count": count, "total_value": float(total_val or 0)})
    return {"pipeline": stages}


@router.get("/revenue", response_model=RevenueMetrics)
async def get_revenue(
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> RevenueMetrics:
    today = date.today()
    pipeline = (await db.execute(select(func.sum(Deal.value)).where(Deal.is_deleted == 0))).scalar_one() or Decimal("0")
    received = (await db.execute(select(func.sum(Deal.amount_received)).where(Deal.is_deleted == 0))).scalar_one() or Decimal("0")
    outstanding = pipeline - received
    overdue = (await db.execute(
        select(func.count(Deal.id)).where(Deal.is_deleted == 0, Deal.payment_status.in_(["pending", "partial"]), Deal.payment_due_date < today)
    )).scalar_one()
    return RevenueMetrics(total_pipeline=pipeline, revenue_received=received, outstanding=outstanding, overdue_count=overdue)


@router.get("/{deal_id}", response_model=DealOut)
async def get_deal(
    deal_id: str,
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> DealOut:
    deal = await db.get(Deal, deal_id)
    if deal is None or deal.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Deal not found"})
    d = {col.name: getattr(deal, col.name) for col in deal.__table__.columns}
    d["owner_name"] = None
    if deal.owner_id:
        u = await db.get(User, deal.owner_id)
        if u:
            d["owner_name"] = u.full_name
    return DealOut(**d)


@router.put("/{deal_id}", response_model=DealOut)
async def update_deal(
    deal_id: str,
    body: DealUpdate,
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> DealOut:
    deal = await db.get(Deal, deal_id)
    if deal is None or deal.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Deal not found"})
    if current_user.hierarchy_level == 2 and deal.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Access denied"})
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(deal, field, value)
    await write_activity(db, current_user.id, "deal.update", "deal", deal.id, {})
    await db.commit()
    await db.refresh(deal)
    d = {col.name: getattr(deal, col.name) for col in deal.__table__.columns}
    d["owner_name"] = None
    return DealOut(**d)


@router.patch("/{deal_id}/stage")
async def update_deal_stage(
    deal_id: str,
    body: DealStageUpdate,
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    deal = await db.get(Deal, deal_id)
    if deal is None or deal.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Deal not found"})
    deal.stage = body.stage
    await write_activity(db, current_user.id, "deal.stage_change", "deal", deal.id, {"stage": body.stage})
    await db.commit()
    return {"message": "Stage updated"}


@router.patch("/{deal_id}/payment")
async def update_deal_payment(
    deal_id: str,
    body: DealPaymentUpdate,
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    deal = await db.get(Deal, deal_id)
    if deal is None or deal.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Deal not found"})
    deal.payment_status = body.payment_status
    if body.amount_received is not None:
        deal.amount_received = body.amount_received
    if body.invoice_number is not None:
        deal.invoice_number = body.invoice_number
    if body.payment_due_date is not None:
        deal.payment_due_date = body.payment_due_date
    await write_activity(db, current_user.id, "deal.payment_update", "deal", deal.id, {"payment_status": body.payment_status})
    await db.commit()
    return {"message": "Payment updated"}
