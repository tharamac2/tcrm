import json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.models.video_call import VideoCallSchedule
from app.models.user import User
from app.api.deps import get_current_user

router = APIRouter(prefix="/video-calls", tags=["video-calls"])

PLATFORMS = ["google_meet", "zoom", "microsoft_teams", "webex", "other"]


class VideoCallCreate(BaseModel):
    title: str
    platform: str = "google_meet"
    meeting_link: Optional[str] = None
    meeting_id: Optional[str] = None
    password: Optional[str] = None
    scheduled_at: datetime
    duration_minutes: int = 30
    lead_id: Optional[str] = None
    attendees: Optional[list[str]] = None
    notes: Optional[str] = None


class VideoCallUpdate(BaseModel):
    title: Optional[str] = None
    meeting_link: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    duration_minutes: Optional[int] = None
    notes: Optional[str] = None
    status: Optional[str] = None


@router.get("")
async def list_video_calls(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    q = select(VideoCallSchedule)
    if current_user.hierarchy_level == 1:
        q = q.where(VideoCallSchedule.host_id == current_user.id)
    result = await db.execute(q.order_by(VideoCallSchedule.scheduled_at.desc()).limit(100))
    calls = result.scalars().all()
    items = []
    for c in calls:
        d = {col.name: getattr(c, col.name) for col in c.__table__.columns}
        host = await db.get(User, c.host_id)
        d["host_name"] = host.full_name if host else None
        items.append(d)
    return {"items": items, "total_count": len(items)}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_video_call(body: VideoCallCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    data = body.model_dump()
    attendees = data.pop("attendees", None)
    vc = VideoCallSchedule(
        **data,
        host_id=current_user.id,
        attendees=json.dumps(attendees) if attendees else None,
    )
    db.add(vc)
    await db.commit()
    await db.refresh(vc)
    return {col.name: getattr(vc, col.name) for col in vc.__table__.columns}


@router.get("/upcoming")
async def upcoming_calls(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    now = datetime.now(timezone.utc)
    q = select(VideoCallSchedule).where(VideoCallSchedule.scheduled_at >= now, VideoCallSchedule.status == "scheduled")
    if current_user.hierarchy_level == 1:
        q = q.where(VideoCallSchedule.host_id == current_user.id)
    result = await db.execute(q.order_by(VideoCallSchedule.scheduled_at.asc()).limit(10))
    calls = result.scalars().all()
    return {"items": [{col.name: getattr(c, col.name) for col in c.__table__.columns} for c in calls]}


@router.patch("/{call_id}")
async def update_video_call(call_id: str, body: VideoCallUpdate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    vc = await db.get(VideoCallSchedule, call_id)
    if not vc:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Call not found"})
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(vc, k, v)
    await db.commit()
    return {col.name: getattr(vc, col.name) for col in vc.__table__.columns}


@router.delete("/{call_id}")
async def cancel_video_call(call_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    vc = await db.get(VideoCallSchedule, call_id)
    if not vc:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Call not found"})
    vc.status = "cancelled"
    await db.commit()
    return {"message": "Call cancelled"}
