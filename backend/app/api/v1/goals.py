from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.models.goal import Goal
from app.models.call_log import CallLog
from app.models.lead import Lead
from app.models.deal import Deal
from app.models.user import User
from app.api.deps import get_current_user, require_level

router = APIRouter(prefix="/goals", tags=["goals"])

VALID_METRICS = {"calls", "leads_created", "leads_converted", "deals_closed", "revenue"}
VALID_PERIODS = {"daily", "weekly", "monthly"}


class GoalCreate(BaseModel):
    user_id: str
    period: str
    metric: str
    target: int
    period_start: datetime
    period_end: datetime


class GoalUpdate(BaseModel):
    target: Optional[int] = None


async def _compute_achieved(db: AsyncSession, user_id: str, metric: str, start: datetime, end: datetime) -> int:
    if metric == "calls":
        return (await db.execute(
            select(func.count(CallLog.id)).where(CallLog.telecaller_id == user_id, CallLog.called_at >= start, CallLog.called_at <= end)
        )).scalar_one()
    elif metric == "leads_created":
        return (await db.execute(
            select(func.count(Lead.id)).where(Lead.created_by == user_id, Lead.is_deleted == 0, Lead.created_at >= start, Lead.created_at <= end)
        )).scalar_one()
    elif metric == "leads_converted":
        return (await db.execute(
            select(func.count(Lead.id)).where(Lead.assigned_to == user_id, Lead.is_deleted == 0, Lead.status == "converted", Lead.updated_at >= start, Lead.updated_at <= end)
        )).scalar_one()
    elif metric == "deals_closed":
        return (await db.execute(
            select(func.count(Deal.id)).where(Deal.owner_id == user_id, Deal.is_deleted == 0, Deal.stage == "payment_received", Deal.updated_at >= start, Deal.updated_at <= end)
        )).scalar_one()
    elif metric == "revenue":
        val = (await db.execute(
            select(func.sum(Deal.amount_received)).where(Deal.owner_id == user_id, Deal.is_deleted == 0, Deal.updated_at >= start, Deal.updated_at <= end)
        )).scalar_one()
        return int(val or 0)
    return 0


@router.get("")
async def list_goals(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    q = select(Goal)
    if current_user.hierarchy_level == 1:
        q = q.where(Goal.user_id == current_user.id)
    result = await db.execute(q.order_by(Goal.created_at.desc()).limit(100))
    goals = result.scalars().all()

    items = []
    for g in goals:
        achieved = await _compute_achieved(db, g.user_id, g.metric, g.period_start, g.period_end)
        items.append({
            "id": g.id, "user_id": g.user_id, "period": g.period,
            "metric": g.metric, "target": g.target, "achieved": achieved,
            "progress_pct": round(min(achieved / g.target * 100, 100), 1) if g.target > 0 else 0,
            "period_start": g.period_start, "period_end": g.period_end,
            "created_at": g.created_at,
        })
    return {"items": items, "total_count": len(items)}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_goal(
    body: GoalCreate,
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    if body.metric not in VALID_METRICS:
        raise HTTPException(status_code=400, detail={"code": "INVALID_METRIC", "message": f"metric must be one of {VALID_METRICS}"})
    if body.period not in VALID_PERIODS:
        raise HTTPException(status_code=400, detail={"code": "INVALID_PERIOD", "message": f"period must be one of {VALID_PERIODS}"})

    goal = Goal(
        user_id=body.user_id, period=body.period, metric=body.metric,
        target=body.target, period_start=body.period_start,
        period_end=body.period_end, created_by=current_user.id,
    )
    db.add(goal)
    await db.commit()
    await db.refresh(goal)
    return {"id": goal.id, "metric": goal.metric, "target": goal.target, "period": goal.period}


@router.get("/my")
async def my_goals(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    now = datetime.now(timezone.utc)
    result = await db.execute(
        select(Goal).where(Goal.user_id == current_user.id, Goal.period_end >= now).order_by(Goal.period_start.desc())
    )
    goals = result.scalars().all()
    items = []
    for g in goals:
        achieved = await _compute_achieved(db, g.user_id, g.metric, g.period_start, g.period_end)
        items.append({
            "id": g.id, "metric": g.metric, "period": g.period,
            "target": g.target, "achieved": achieved,
            "progress_pct": round(min(achieved / g.target * 100, 100), 1) if g.target > 0 else 0,
            "period_start": str(g.period_start), "period_end": str(g.period_end),
        })
    return {"items": items}


@router.delete("/{goal_id}")
async def delete_goal(
    goal_id: str,
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    goal = await db.get(Goal, goal_id)
    if not goal:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Goal not found"})
    await db.delete(goal)
    await db.commit()
    return {"message": "Deleted"}
