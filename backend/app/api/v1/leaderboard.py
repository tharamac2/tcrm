from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.core.database import get_db
from app.models.call_log import CallLog
from app.models.lead import Lead
from app.models.deal import Deal
from app.models.user import User
from app.api.deps import require_level

router = APIRouter(prefix="/leaderboard", tags=["leaderboard"])


@router.get("")
async def get_leaderboard(
    period: str = Query("monthly", pattern="^(daily|weekly|monthly|all_time)$"),
    metric: str = Query("calls", pattern="^(calls|leads_converted|revenue)$"),
    current_user: User = Depends(require_level(1)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    now = datetime.now(timezone.utc)
    if period == "daily":
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    elif period == "weekly":
        start = now - timedelta(days=now.weekday())
        start = start.replace(hour=0, minute=0, second=0, microsecond=0)
    elif period == "monthly":
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    else:
        start = datetime(2020, 1, 1, tzinfo=timezone.utc)

    if metric == "calls":
        result = await db.execute(
            select(User.id, User.full_name, func.count(CallLog.id).label("score"))
            .join(CallLog, CallLog.telecaller_id == User.id)
            .where(CallLog.called_at >= start, User.is_deleted == 0)
            .group_by(User.id, User.full_name)
            .order_by(func.count(CallLog.id).desc())
            .limit(20)
        )
    elif metric == "leads_converted":
        result = await db.execute(
            select(User.id, User.full_name, func.count(Lead.id).label("score"))
            .join(Lead, Lead.assigned_to == User.id)
            .where(Lead.status == "converted", Lead.is_deleted == 0, Lead.updated_at >= start, User.is_deleted == 0)
            .group_by(User.id, User.full_name)
            .order_by(func.count(Lead.id).desc())
            .limit(20)
        )
    else:  # revenue
        result = await db.execute(
            select(User.id, User.full_name, func.sum(Deal.amount_received).label("score"))
            .join(Deal, Deal.owner_id == User.id)
            .where(Deal.is_deleted == 0, Deal.updated_at >= start, User.is_deleted == 0)
            .group_by(User.id, User.full_name)
            .order_by(func.sum(Deal.amount_received).desc())
            .limit(20)
        )

    rows = result.all()
    rankings = [
        {"rank": i + 1, "user_id": r[0], "name": r[1], "score": float(r[2] or 0)}
        for i, r in enumerate(rows)
    ]

    return {"period": period, "metric": metric, "rankings": rankings}
