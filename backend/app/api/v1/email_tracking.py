"""Email open tracking via 1x1 pixel image."""
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.models.email_tracking import TrackedEmail
from app.models.user import User
from app.api.deps import get_current_user

router = APIRouter(prefix="/email-tracking", tags=["email-tracking"])

PIXEL_PNG = bytes([
    0x89,0x50,0x4e,0x47,0x0d,0x0a,0x1a,0x0a,0x00,0x00,0x00,0x0d,0x49,0x48,0x44,0x52,
    0x00,0x00,0x00,0x01,0x00,0x00,0x00,0x01,0x08,0x02,0x00,0x00,0x00,0x90,0x77,0x53,
    0xde,0x00,0x00,0x00,0x0c,0x49,0x44,0x41,0x54,0x08,0xd7,0x63,0xf8,0xcf,0xc0,0x00,
    0x00,0x00,0x02,0x00,0x01,0xe2,0x21,0xbc,0x33,0x00,0x00,0x00,0x00,0x49,0x45,0x4e,
    0x44,0xae,0x42,0x60,0x82,
])


class TrackEmailCreate(BaseModel):
    lead_id: Optional[str] = None
    to_email: str
    subject: str


@router.post("/track")
async def create_tracked_email(body: TrackEmailCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    pixel_id = str(uuid.uuid4())
    tracked = TrackedEmail(lead_id=body.lead_id, sent_by=current_user.id, to_email=body.to_email, subject=body.subject, tracking_pixel_id=pixel_id)
    db.add(tracked)
    await db.commit()
    return {"tracking_pixel_id": pixel_id, "pixel_url": f"/api/v1/email-tracking/pixel/{pixel_id}"}


@router.get("/pixel/{pixel_id}")
async def track_open(pixel_id: str, request: Request, db: AsyncSession = Depends(get_db)) -> Response:
    tracked = (await db.execute(select(TrackedEmail).where(TrackedEmail.tracking_pixel_id == pixel_id))).scalar_one_or_none()
    if tracked:
        now = datetime.now(timezone.utc)
        tracked.open_count += 1
        if not tracked.first_opened_at:
            tracked.first_opened_at = now
        tracked.last_opened_at = now
        await db.commit()
    return Response(content=PIXEL_PNG, media_type="image/png", headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"})


@router.get("")
async def list_tracked_emails(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    q = select(TrackedEmail)
    if current_user.hierarchy_level == 1:
        q = q.where(TrackedEmail.sent_by == current_user.id)
    result = await db.execute(q.order_by(TrackedEmail.sent_at.desc()).limit(100))
    emails = result.scalars().all()
    return {"items": [{c.name: getattr(e, c.name) for c in e.__table__.columns} for e in emails]}


@router.get("/stats")
async def email_tracking_stats(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    from sqlalchemy import func
    q = select(func.count(TrackedEmail.id), func.sum(TrackedEmail.open_count))
    if current_user.hierarchy_level == 1:
        q = q.where(TrackedEmail.sent_by == current_user.id)
    total, total_opens = (await db.execute(q)).one()
    opened = (await db.execute(
        select(func.count(TrackedEmail.id)).where(TrackedEmail.open_count > 0, *([] if current_user.hierarchy_level > 1 else [TrackedEmail.sent_by == current_user.id]))
    )).scalar_one()
    return {"total_sent": total or 0, "total_opens": total_opens or 0, "unique_opens": opened, "open_rate": round(opened / (total or 1) * 100, 1)}
