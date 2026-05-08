from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.core.database import get_db
from app.models.activity_log import ActivityLog
from app.models.user import User
from app.api.deps import require_level

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("")
async def get_audit_log(
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    user_id: str = Query(None),
    entity_type: str = Query(None),
    action: str = Query(None),
    start_date: str = Query(None),
    end_date: str = Query(None),
    current_user: User = Depends(require_level(3)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    q = select(ActivityLog)
    if user_id:
        q = q.where(ActivityLog.user_id == user_id)
    if entity_type:
        q = q.where(ActivityLog.entity_type == entity_type)
    if action:
        q = q.where(ActivityLog.action.ilike(f"%{action}%"))
    if start_date:
        q = q.where(ActivityLog.created_at >= start_date)
    if end_date:
        q = q.where(ActivityLog.created_at <= end_date)

    total = (await db.execute(select(func.count()).select_from(q.subquery()))).scalar_one()
    result = await db.execute(q.order_by(ActivityLog.created_at.desc()).offset((page - 1) * limit).limit(limit))
    logs = result.scalars().all()

    items = []
    for log in logs:
        user = await db.get(User, log.user_id)
        items.append({
            "id": log.id, "user_id": log.user_id,
            "user_name": user.full_name if user else "Unknown",
            "action": log.action, "entity_type": log.entity_type,
            "entity_id": log.entity_id, "metadata": log.metadata_,
            "ip_address": log.ip_address, "created_at": log.created_at,
        })

    return {"items": items, "total_count": total, "has_next": (page * limit) < total}
