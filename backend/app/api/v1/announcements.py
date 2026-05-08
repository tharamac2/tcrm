from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.models.announcement import Announcement, AnnouncementRead
from app.models.user import User
from app.api.deps import get_current_user, require_level

router = APIRouter(prefix="/announcements", tags=["announcements"])


class AnnouncementCreate(BaseModel):
    title: str
    body: str
    priority: str = "normal"
    target_role: Optional[str] = None
    target_level: Optional[int] = None
    expires_at: Optional[datetime] = None


@router.get("")
async def list_announcements(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    q = select(Announcement).where(Announcement.is_deleted == 0).order_by(Announcement.created_at.desc())
    result = await db.execute(q)
    announcements = result.scalars().all()

    items = []
    for a in announcements:
        read_result = await db.execute(
            select(AnnouncementRead).where(AnnouncementRead.announcement_id == a.id, AnnouncementRead.user_id == current_user.id)
        )
        is_read = read_result.scalar_one_or_none() is not None
        read_count = (await db.execute(select(func.count(AnnouncementRead.id)).where(AnnouncementRead.announcement_id == a.id))).scalar_one()
        d = {c.name: getattr(a, c.name) for c in a.__table__.columns}
        d["is_read"] = is_read
        d["read_count"] = read_count
        items.append(d)

    return {"items": items, "total_count": len(items), "unread_count": sum(1 for i in items if not i["is_read"])}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_announcement(body: AnnouncementCreate, current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    a = Announcement(**body.model_dump(), created_by=current_user.id)
    db.add(a)
    await db.commit()
    await db.refresh(a)
    return {c.name: getattr(a, c.name) for c in a.__table__.columns}


@router.post("/{announcement_id}/read")
async def mark_announcement_read(announcement_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    existing = (await db.execute(
        select(AnnouncementRead).where(AnnouncementRead.announcement_id == announcement_id, AnnouncementRead.user_id == current_user.id)
    )).scalar_one_or_none()
    if not existing:
        db.add(AnnouncementRead(announcement_id=announcement_id, user_id=current_user.id))
        await db.commit()
    return {"message": "Marked as read"}


@router.get("/{announcement_id}/readers")
async def get_readers(announcement_id: str, current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    result = await db.execute(select(AnnouncementRead).where(AnnouncementRead.announcement_id == announcement_id))
    reads = result.scalars().all()
    items = []
    for r in reads:
        u = await db.get(User, r.user_id)
        items.append({"user_id": r.user_id, "user_name": u.full_name if u else "Unknown", "read_at": r.read_at})
    return {"readers": items, "count": len(items)}


@router.delete("/{announcement_id}")
async def delete_announcement(announcement_id: str, current_user: User = Depends(require_level(3)), db: AsyncSession = Depends(get_db)) -> dict:
    a = await db.get(Announcement, announcement_id)
    if not a:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Not found"})
    a.is_deleted = 1
    await db.commit()
    return {"message": "Deleted"}
