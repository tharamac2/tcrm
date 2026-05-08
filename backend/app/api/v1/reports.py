from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from decimal import Decimal
from app.core.database import get_db
from app.models.lead import Lead
from app.models.deal import Deal
from app.models.call_log import CallLog
from app.models.campaign import Campaign
from app.models.user import User
from app.api.deps import require_level

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/leads")
async def leads_report(
    start_date: str = Query(None),
    end_date: str = Query(None),
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    q = select(Lead).where(Lead.is_deleted == 0)
    if start_date:
        q = q.where(Lead.created_at >= start_date)
    if end_date:
        q = q.where(Lead.created_at <= end_date)

    by_source_result = await db.execute(
        select(Lead.source, func.count(Lead.id)).where(Lead.is_deleted == 0).group_by(Lead.source)
    )
    by_status_result = await db.execute(
        select(Lead.status, func.count(Lead.id)).where(Lead.is_deleted == 0).group_by(Lead.status)
    )
    total = (await db.execute(select(func.count(Lead.id)).where(Lead.is_deleted == 0))).scalar_one()

    return {
        "total": total,
        "by_source": {s: cnt for s, cnt in by_source_result.all()},
        "by_status": {s: cnt for s, cnt in by_status_result.all()},
    }


@router.get("/revenue")
async def revenue_report(
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    now = datetime.now(timezone.utc)
    monthly = []
    for i in range(5, -1, -1):
        month_offset = now.month - i
        year = now.year
        while month_offset <= 0:
            month_offset += 12
            year -= 1
        m_start = now.replace(year=year, month=month_offset, day=1, hour=0, minute=0, second=0, microsecond=0)
        if month_offset == 12:
            m_end = m_start.replace(year=year + 1, month=1)
        else:
            m_end = m_start.replace(month=month_offset + 1)
        rev = (await db.execute(
            select(func.sum(Deal.amount_received)).where(Deal.is_deleted == 0, Deal.created_at >= m_start, Deal.created_at < m_end)
        )).scalar_one() or Decimal("0")
        monthly.append({"month": m_start.strftime("%Y-%m"), "revenue": float(rev)})

    by_owner_result = await db.execute(
        select(User.full_name, func.sum(Deal.amount_received))
        .join(Deal, Deal.owner_id == User.id)
        .where(Deal.is_deleted == 0)
        .group_by(User.id, User.full_name)
    )
    by_owner = [{"owner": name, "revenue": float(rev or 0)} for name, rev in by_owner_result.all()]

    return {"monthly": monthly, "by_owner": by_owner}


@router.get("/campaigns")
async def campaigns_report(
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(select(Campaign).where(Campaign.is_deleted == 0))
    campaigns = result.scalars().all()
    items = []
    for c in campaigns:
        total = (await db.execute(select(func.count(Lead.id)).where(Lead.campaign_id == c.id, Lead.is_deleted == 0))).scalar_one()
        converted = (await db.execute(select(func.count(Lead.id)).where(Lead.campaign_id == c.id, Lead.is_deleted == 0, Lead.status == "converted"))).scalar_one()
        items.append({
            "id": c.id, "name": c.name, "channel": c.channel,
            "total_leads": total, "converted": converted,
            "conversion_rate": round(converted / total * 100, 1) if total > 0 else 0,
            "budget": float(c.budget or 0), "spent": float(c.spent or 0),
        })
    return {"campaigns": items}


@router.get("/telecaller")
async def telecaller_report(
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(
        select(User.id, User.full_name, func.count(CallLog.id).label("calls"))
        .outerjoin(CallLog, CallLog.telecaller_id == User.id)
        .where(User.is_deleted == 0)
        .group_by(User.id, User.full_name)
    )
    rows = result.all()
    items = []
    for uid, name, calls in rows:
        converted = (await db.execute(
            select(func.count(Lead.id)).where(Lead.assigned_to == uid, Lead.is_deleted == 0, Lead.status == "converted")
        )).scalar_one()
        items.append({"user_id": uid, "name": name, "calls_made": calls, "leads_converted": converted})
    return {"telecallers": items}


@router.get("/outstanding")
async def outstanding_report(
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(
        select(Deal).where(Deal.is_deleted == 0, Deal.payment_status.in_(["pending", "partial", "overdue"]))
        .order_by(Deal.payment_due_date.asc())
    )
    deals = result.scalars().all()
    items = [
        {
            "id": d.id, "title": d.title, "value": float(d.value),
            "amount_received": float(d.amount_received),
            "outstanding": float(d.value) - float(d.amount_received),
            "payment_status": d.payment_status, "due_date": str(d.payment_due_date),
            "invoice_number": d.invoice_number,
        }
        for d in deals
    ]
    return {"deals": items, "total_outstanding": sum(i["outstanding"] for i in items)}
