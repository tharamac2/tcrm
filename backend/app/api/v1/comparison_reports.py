"""Compare current period vs previous period metrics."""
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from decimal import Decimal
from app.core.database import get_db
from app.models.lead import Lead
from app.models.deal import Deal
from app.models.call_log import CallLog
from app.api.deps import require_level
from app.models.user import User

router = APIRouter(prefix="/comparison", tags=["comparison"])


def _change_pct(current: float, previous: float) -> float:
    if previous == 0:
        return 100.0 if current > 0 else 0.0
    return round((current - previous) / previous * 100, 1)


@router.get("")
async def compare_periods(
    period: str = Query("monthly", pattern="^(weekly|monthly|quarterly)$"),
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    now = datetime.now(timezone.utc)
    if period == "weekly":
        cur_start = now - timedelta(days=now.weekday())
        cur_start = cur_start.replace(hour=0, minute=0, second=0, microsecond=0)
        prev_start = cur_start - timedelta(weeks=1)
        prev_end = cur_start
    elif period == "quarterly":
        month = now.month
        q_start_month = ((month - 1) // 3) * 3 + 1
        cur_start = now.replace(month=q_start_month, day=1, hour=0, minute=0, second=0, microsecond=0)
        prev_start = cur_start.replace(month=q_start_month - 3 if q_start_month > 3 else 12 - (3 - q_start_month), year=now.year if q_start_month > 3 else now.year - 1)
        prev_end = cur_start
    else:
        cur_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if cur_start.month == 1:
            prev_start = cur_start.replace(year=cur_start.year - 1, month=12)
        else:
            prev_start = cur_start.replace(month=cur_start.month - 1)
        prev_end = cur_start

    async def _leads(start, end):
        return (await db.execute(select(func.count(Lead.id)).where(Lead.is_deleted == 0, Lead.created_at >= start, Lead.created_at < end))).scalar_one()

    async def _revenue(start, end):
        v = (await db.execute(select(func.sum(Deal.amount_received)).where(Deal.is_deleted == 0, Deal.created_at >= start, Deal.created_at < end))).scalar_one()
        return float(v or Decimal("0"))

    async def _calls(start, end):
        return (await db.execute(select(func.count(CallLog.id)).where(CallLog.called_at >= start, CallLog.called_at < end))).scalar_one()

    async def _conversions(start, end):
        return (await db.execute(select(func.count(Lead.id)).where(Lead.is_deleted == 0, Lead.status == "converted", Lead.updated_at >= start, Lead.updated_at < end))).scalar_one()

    cur_leads   = await _leads(cur_start, now)
    prev_leads  = await _leads(prev_start, prev_end)
    cur_rev     = await _revenue(cur_start, now)
    prev_rev    = await _revenue(prev_start, prev_end)
    cur_calls   = await _calls(cur_start, now)
    prev_calls  = await _calls(prev_start, prev_end)
    cur_conv    = await _conversions(cur_start, now)
    prev_conv   = await _conversions(prev_start, prev_end)

    return {
        "period": period,
        "current_label": cur_start.strftime("%b %Y" if period == "monthly" else "W%W %Y"),
        "previous_label": prev_start.strftime("%b %Y" if period == "monthly" else "W%W %Y"),
        "metrics": {
            "leads":       {"current": cur_leads,  "previous": prev_leads,  "change_pct": _change_pct(cur_leads, prev_leads)},
            "revenue":     {"current": cur_rev,    "previous": prev_rev,    "change_pct": _change_pct(cur_rev, prev_rev)},
            "calls":       {"current": cur_calls,  "previous": prev_calls,  "change_pct": _change_pct(cur_calls, prev_calls)},
            "conversions": {"current": cur_conv,   "previous": prev_conv,   "change_pct": _change_pct(cur_conv, prev_conv)},
        },
    }
