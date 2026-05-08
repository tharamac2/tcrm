"""Advanced analytics: funnel, heatmap, forecasting, scorecard, lost reasons."""
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, text
from decimal import Decimal
from app.core.database import get_db
from app.models.lead import Lead
from app.models.deal import Deal
from app.models.call_log import CallLog
from app.models.user import User
from app.api.deps import require_level, get_current_user

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/funnel")
async def conversion_funnel(
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Lead conversion funnel from New → Converted."""
    statuses = ["new", "contacted", "interested", "converted"]
    funnel = []
    for i, s in enumerate(statuses):
        count = (await db.execute(select(func.count(Lead.id)).where(Lead.is_deleted == 0, Lead.status == s))).scalar_one()
        funnel.append({"stage": s, "count": count, "order": i + 1})
    total = funnel[0]["count"] if funnel else 1
    for item in funnel:
        item["conversion_rate"] = round(item["count"] / total * 100, 1) if total > 0 else 0
    return {"funnel": funnel}


@router.get("/lost-reasons")
async def lost_reasons(
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Analyze lost & not_interested leads by source and count."""
    lost_by_source = await db.execute(
        select(Lead.source, func.count(Lead.id))
        .where(Lead.is_deleted == 0, Lead.status.in_(["lost", "not_interested"]))
        .group_by(Lead.source)
        .order_by(func.count(Lead.id).desc())
    )
    total_lost = (await db.execute(
        select(func.count(Lead.id)).where(Lead.is_deleted == 0, Lead.status.in_(["lost", "not_interested"]))
    )).scalar_one()
    total_all = (await db.execute(select(func.count(Lead.id)).where(Lead.is_deleted == 0))).scalar_one()
    by_source = [{"source": s, "count": cnt} for s, cnt in lost_by_source.all()]
    return {"total_lost": total_lost, "loss_rate": round(total_lost / total_all * 100, 1) if total_all else 0, "by_source": by_source}


@router.get("/heatmap")
async def call_heatmap(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Call volume by hour (0–23) and day of week (0=Mon … 6=Sun)."""
    q = select(CallLog.called_at)
    if current_user.hierarchy_level == 1:
        q = q.where(CallLog.telecaller_id == current_user.id)
    result = await db.execute(q)
    times = [row[0] for row in result.all()]

    grid: dict[str, dict[str, int]] = {}
    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    for d in days:
        grid[d] = {str(h): 0 for h in range(24)}

    for t in times:
        if t is None:
            continue
        if hasattr(t, "weekday"):
            dow = days[t.weekday()]
            hour = str(t.hour)
        else:
            continue
        grid[dow][hour] = grid[dow].get(hour, 0) + 1

    cells = []
    for d, hours in grid.items():
        for h, cnt in hours.items():
            cells.append({"day": d, "hour": int(h), "count": cnt})

    return {"cells": cells}


@router.get("/forecast")
async def sales_forecast(
    months_ahead: int = Query(3, ge=1, le=12),
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Simple linear regression forecast of monthly revenue."""
    now = datetime.now(timezone.utc)
    historical = []
    for i in range(5, -1, -1):
        m = now.month - i
        y = now.year
        while m <= 0:
            m += 12
            y -= 1
        start = now.replace(year=y, month=m, day=1, hour=0, minute=0, second=0, microsecond=0)
        end = (start.replace(month=m % 12 + 1, year=y + (1 if m == 12 else 0)) if m < 12 else start.replace(year=y + 1, month=1))
        rev = (await db.execute(
            select(func.sum(Deal.amount_received)).where(Deal.is_deleted == 0, Deal.created_at >= start, Deal.created_at < end)
        )).scalar_one() or Decimal("0")
        historical.append({"month": start.strftime("%Y-%m"), "revenue": float(rev), "type": "actual"})

    if len(historical) >= 2:
        vals = [h["revenue"] for h in historical]
        n = len(vals)
        avg_growth = (vals[-1] - vals[0]) / max(n - 1, 1) if vals[0] != vals[-1] else 0
        last_rev = vals[-1]
    else:
        avg_growth = 0
        last_rev = 0

    forecast = list(historical)
    last_month = datetime.strptime(historical[-1]["month"], "%Y-%m")
    for i in range(1, months_ahead + 1):
        m = last_month.month + i
        y = last_month.year
        while m > 12:
            m -= 12
            y += 1
        predicted = max(0, last_rev + avg_growth * i)
        forecast.append({"month": f"{y}-{m:02d}", "revenue": round(predicted, 2), "type": "forecast"})

    return {"forecast": forecast, "avg_monthly_growth": round(avg_growth, 2)}


@router.get("/scorecard")
async def telecaller_scorecard(
    user_id: str = Query(None),
    period: str = Query("monthly"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Comprehensive performance scorecard for a telecaller."""
    target_id = user_id if user_id and current_user.hierarchy_level >= 2 else current_user.id

    now = datetime.now(timezone.utc)
    if period == "daily":
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    elif period == "weekly":
        start = now - timedelta(days=now.weekday())
        start = start.replace(hour=0, minute=0, second=0, microsecond=0)
    else:
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    calls_made = (await db.execute(select(func.count(CallLog.id)).where(CallLog.telecaller_id == target_id, CallLog.called_at >= start))).scalar_one()
    calls_answered = (await db.execute(select(func.count(CallLog.id)).where(CallLog.telecaller_id == target_id, CallLog.called_at >= start, CallLog.outcome == "answered"))).scalar_one()
    leads_assigned = (await db.execute(select(func.count(Lead.id)).where(Lead.assigned_to == target_id, Lead.is_deleted == 0))).scalar_one()
    leads_converted = (await db.execute(select(func.count(Lead.id)).where(Lead.assigned_to == target_id, Lead.is_deleted == 0, Lead.status == "converted"))).scalar_one()
    avg_duration = (await db.execute(select(func.avg(CallLog.duration_minutes)).where(CallLog.telecaller_id == target_id, CallLog.called_at >= start))).scalar_one() or 0

    answer_rate = round(calls_answered / calls_made * 100, 1) if calls_made else 0
    conv_rate = round(leads_converted / leads_assigned * 100, 1) if leads_assigned else 0

    score = min(100, int(
        (min(calls_made, 20) / 20 * 30) +
        (answer_rate / 100 * 30) +
        (conv_rate / 100 * 40)
    ))

    user = await db.get(User, target_id)
    return {
        "user_id": target_id,
        "user_name": user.full_name if user else "Unknown",
        "period": period,
        "calls_made": calls_made,
        "calls_answered": calls_answered,
        "answer_rate": answer_rate,
        "leads_assigned": leads_assigned,
        "leads_converted": leads_converted,
        "conversion_rate": conv_rate,
        "avg_call_duration": round(float(avg_duration), 1),
        "performance_score": score,
        "grade": "A" if score >= 80 else "B" if score >= 60 else "C" if score >= 40 else "D",
    }
