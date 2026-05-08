from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from decimal import Decimal
from app.core.database import get_db
from app.models.lead import Lead
from app.models.deal import Deal
from app.models.task import Task
from app.models.call_log import CallLog
from app.models.user import User
from app.models.campaign import Campaign
from app.models.escalation import Escalation
from app.api.deps import get_current_user, require_level

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/personal")
async def personal_dashboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start.replace(hour=23, minute=59, second=59)

    my_leads = (await db.execute(
        select(func.count(Lead.id)).where(Lead.assigned_to == current_user.id, Lead.is_deleted == 0)
    )).scalar_one()
    follow_ups = (await db.execute(
        select(func.count(Lead.id)).where(
            Lead.assigned_to == current_user.id, Lead.is_deleted == 0,
            Lead.next_follow_up >= today_start, Lead.next_follow_up <= today_end
        )
    )).scalar_one()
    my_tasks = (await db.execute(
        select(func.count(Task.id)).where(Task.assigned_to == current_user.id, Task.is_deleted == 0, Task.status != "completed")
    )).scalar_one()

    return {"my_leads": my_leads, "follow_ups_today": follow_ups, "pending_tasks": my_tasks}


@router.get("/team")
async def team_dashboard(
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    total_leads = (await db.execute(select(func.count(Lead.id)).where(Lead.is_deleted == 0))).scalar_one()
    open_tasks = (await db.execute(select(func.count(Task.id)).where(Task.is_deleted == 0, Task.status != "completed"))).scalar_one()
    completed_tasks = (await db.execute(select(func.count(Task.id)).where(Task.is_deleted == 0, Task.status == "completed"))).scalar_one()
    completion_rate = (completed_tasks / (open_tasks + completed_tasks) * 100) if (open_tasks + completed_tasks) > 0 else 0
    return {"total_leads": total_leads, "open_tasks": open_tasks, "task_completion_rate": round(completion_rate, 1)}


@router.get("/telecaller")
async def telecaller_dashboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = today_start - timedelta(days=now.weekday())

    leads_assigned = (await db.execute(
        select(func.count(Lead.id)).where(Lead.assigned_to == current_user.id, Lead.is_deleted == 0)
    )).scalar_one()
    follow_ups_today = (await db.execute(
        select(func.count(Lead.id)).where(
            Lead.assigned_to == current_user.id, Lead.is_deleted == 0,
            Lead.next_follow_up >= today_start
        )
    )).scalar_one()
    calls_today = (await db.execute(
        select(func.count(CallLog.id)).where(CallLog.telecaller_id == current_user.id, CallLog.called_at >= today_start)
    )).scalar_one()
    calls_week = (await db.execute(
        select(func.count(CallLog.id)).where(CallLog.telecaller_id == current_user.id, CallLog.called_at >= week_start)
    )).scalar_one()

    outcomes_result = await db.execute(
        select(CallLog.outcome, func.count(CallLog.id)).where(CallLog.telecaller_id == current_user.id).group_by(CallLog.outcome)
    )
    outcomes = {row[0]: row[1] for row in outcomes_result.all()}

    daily_calls = []
    for i in range(6, -1, -1):
        day_start = today_start - timedelta(days=i)
        day_end = day_start + timedelta(days=1)
        count = (await db.execute(
            select(func.count(CallLog.id)).where(CallLog.telecaller_id == current_user.id, CallLog.called_at >= day_start, CallLog.called_at < day_end)
        )).scalar_one()
        daily_calls.append({"date": day_start.strftime("%Y-%m-%d"), "count": count})

    return {
        "leads_assigned": leads_assigned,
        "follow_ups_today": follow_ups_today,
        "calls_today": calls_today,
        "calls_this_week": calls_week,
        "call_outcomes": outcomes,
        "daily_calls": daily_calls,
    }


@router.get("/marketing")
async def marketing_dashboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    active_campaigns = (await db.execute(
        select(func.count(Campaign.id)).where(Campaign.status == "active", Campaign.is_deleted == 0)
    )).scalar_one()
    total_leads = (await db.execute(select(func.count(Lead.id)).where(Lead.is_deleted == 0))).scalar_one()
    leads_this_month = (await db.execute(
        select(func.count(Lead.id)).where(Lead.is_deleted == 0, Lead.created_at >= month_start)
    )).scalar_one()
    converted = (await db.execute(
        select(func.count(Lead.id)).where(Lead.is_deleted == 0, Lead.status == "converted")
    )).scalar_one()
    conv_rate = (converted / total_leads * 100) if total_leads > 0 else 0

    sources_result = await db.execute(
        select(Lead.source, func.count(Lead.id)).where(Lead.is_deleted == 0).group_by(Lead.source)
    )
    by_source = {s: cnt for s, cnt in sources_result.all()}

    return {
        "active_campaigns": active_campaigns,
        "total_leads": total_leads,
        "leads_this_month": leads_this_month,
        "conversion_rate": round(conv_rate, 1),
        "leads_by_source": by_source,
    }


@router.get("/accounts")
async def accounts_dashboard(
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    from datetime import date
    today = date.today()

    total_pipeline = (await db.execute(select(func.sum(Deal.value)).where(Deal.is_deleted == 0))).scalar_one() or Decimal("0")
    revenue_received = (await db.execute(select(func.sum(Deal.amount_received)).where(Deal.is_deleted == 0))).scalar_one() or Decimal("0")
    outstanding = float(total_pipeline) - float(revenue_received)
    overdue_deals_result = await db.execute(
        select(Deal).where(Deal.is_deleted == 0, Deal.payment_status.in_(["pending", "partial"]), Deal.payment_due_date < today)
    )
    overdue_deals = overdue_deals_result.scalars().all()

    stages_result = await db.execute(
        select(Deal.stage, func.count(Deal.id), func.sum(Deal.value)).where(Deal.is_deleted == 0).group_by(Deal.stage)
    )
    by_stage = [{"stage": s, "count": cnt, "value": float(val or 0)} for s, cnt, val in stages_result.all()]

    payment_result = await db.execute(
        select(Deal.payment_status, func.count(Deal.id)).where(Deal.is_deleted == 0).group_by(Deal.payment_status)
    )
    by_payment = {s: cnt for s, cnt in payment_result.all()}

    return {
        "total_pipeline": float(total_pipeline),
        "revenue_received": float(revenue_received),
        "outstanding": outstanding,
        "overdue_count": len(overdue_deals),
        "by_stage": by_stage,
        "by_payment_status": by_payment,
        "overdue_deals": [{"id": d.id, "title": d.title, "value": float(d.value), "due": str(d.payment_due_date)} for d in overdue_deals[:10]],
    }


@router.get("/operations")
async def operations_dashboard(
    current_user: User = Depends(require_level(3)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    open_escalations = (await db.execute(
        select(func.count(Escalation.id)).where(Escalation.status == "open")
    )).scalar_one()
    now = datetime.now(timezone.utc)
    overdue_tasks = (await db.execute(
        select(func.count(Task.id)).where(Task.is_deleted == 0, Task.due_date < now, Task.status.in_(["pending", "in_progress"]))
    )).scalar_one()
    active_users = (await db.execute(
        select(func.count(User.id)).where(User.status == "active", User.is_deleted == 0)
    )).scalar_one()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    leads_today = (await db.execute(
        select(func.count(Lead.id)).where(Lead.is_deleted == 0, Lead.created_at >= today_start)
    )).scalar_one()

    return {
        "open_escalations": open_escalations,
        "overdue_tasks": overdue_tasks,
        "active_users": active_users,
        "leads_today": leads_today,
    }


@router.get("/executive")
async def executive_dashboard(
    current_user: User = Depends(require_level(4)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    total_revenue = (await db.execute(select(func.sum(Deal.amount_received)).where(Deal.is_deleted == 0))).scalar_one() or Decimal("0")
    total_leads = (await db.execute(select(func.count(Lead.id)).where(Lead.is_deleted == 0))).scalar_one()
    converted = (await db.execute(select(func.count(Lead.id)).where(Lead.is_deleted == 0, Lead.status == "converted"))).scalar_one()
    conv_rate = (converted / total_leads * 100) if total_leads > 0 else 0
    active_users = (await db.execute(select(func.count(User.id)).where(User.status == "active", User.is_deleted == 0))).scalar_one()

    now = datetime.now(timezone.utc)
    revenue_trend = []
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
        revenue_trend.append({"month": m_start.strftime("%Y-%m"), "revenue": float(rev)})

    sources_result = await db.execute(
        select(Lead.source, func.count(Lead.id)).where(Lead.is_deleted == 0).group_by(Lead.source)
    )
    by_source = [{"source": s, "count": cnt} for s, cnt in sources_result.all()]

    return {
        "total_revenue": float(total_revenue),
        "total_leads": total_leads,
        "conversion_rate": round(conv_rate, 1),
        "active_users": active_users,
        "revenue_trend": revenue_trend,
        "leads_by_source": by_source,
    }
