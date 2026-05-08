from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.core.database import get_db
from app.models.notification import Notification
from app.models.user import User
from app.schemas.notification import NotificationOut, NotificationListResponse
from app.api.deps import get_current_user

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=NotificationListResponse)
async def list_notifications(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> NotificationListResponse:
    q = select(Notification).where(Notification.user_id == current_user.id)
    total = (await db.execute(select(func.count()).select_from(q.subquery()))).scalar_one()
    unread = (await db.execute(
        select(func.count(Notification.id)).where(Notification.user_id == current_user.id, Notification.is_read == 0)
    )).scalar_one()
    result = await db.execute(q.order_by(Notification.created_at.desc()).offset((page - 1) * limit).limit(limit))
    notifications = result.scalars().all()
    items = [NotificationOut(**{col.name: getattr(n, col.name) for col in n.__table__.columns}) for n in notifications]
    return NotificationListResponse(items=items, total_count=total, has_next=(page * limit) < total, unread_count=unread)


@router.patch("/{notification_id}/read")
async def mark_read(
    notification_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    n = await db.get(Notification, notification_id)
    if n and n.user_id == current_user.id:
        n.is_read = 1
        await db.commit()
    return {"message": "Marked as read"}


@router.post("/mark-all-read")
async def mark_all_read(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    from sqlalchemy import update
    await db.execute(
        update(Notification).where(Notification.user_id == current_user.id, Notification.is_read == 0).values(is_read=1)
    )
    await db.commit()
    return {"message": "All notifications marked as read"}
