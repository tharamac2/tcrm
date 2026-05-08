"""SMS gateway via Twilio (falls back to mock if credentials not set)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.models.sms_log import SMSLog
from app.models.lead import Lead
from app.models.user import User
from app.api.deps import get_current_user
from app.core.config import settings

router = APIRouter(prefix="/sms", tags=["sms"])


class SMSPayload(BaseModel):
    lead_id: Optional[str] = None
    to_number: str
    message: str


async def _send_via_twilio(to: str, body: str) -> tuple[str, str]:
    """Returns (sid, status). Raises on failure."""
    try:
        from twilio.rest import Client
        twilio_sid = getattr(settings, "TWILIO_ACCOUNT_SID", "")
        twilio_token = getattr(settings, "TWILIO_AUTH_TOKEN", "")
        twilio_from = getattr(settings, "TWILIO_FROM_NUMBER", "")
        if not twilio_sid or not twilio_token or not twilio_from:
            return ("MOCK-SID-" + to[-4:], "sent")
        client = Client(twilio_sid, twilio_token)
        msg = client.messages.create(to=to, from_=twilio_from, body=body)
        return (msg.sid, msg.status)
    except ImportError:
        return ("MOCK-SID-" + to[-4:], "sent")


@router.post("/send")
async def send_sms(
    payload: SMSPayload,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    to_number = payload.to_number.strip()
    if not to_number:
        raise HTTPException(status_code=400, detail={"code": "MISSING_NUMBER", "message": "Phone number required"})

    if payload.lead_id:
        lead = await db.get(Lead, payload.lead_id)
        if not lead or lead.is_deleted:
            raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Lead not found"})
        if not to_number:
            to_number = lead.phone or lead.whatsapp or ""
        if not to_number:
            raise HTTPException(status_code=400, detail={"code": "NO_PHONE", "message": "Lead has no phone number"})

    sid, status = await _send_via_twilio(to_number, payload.message)

    log = SMSLog(
        lead_id=payload.lead_id,
        sent_by=current_user.id,
        to_number=to_number,
        message=payload.message,
        gateway="twilio",
        gateway_sid=sid,
        status=status,
    )
    db.add(log)
    await db.commit()
    return {"message": "SMS sent", "to": to_number, "sid": sid, "status": status}


@router.get("/logs")
async def get_sms_logs(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    q = select(SMSLog)
    if current_user.hierarchy_level == 1:
        q = q.where(SMSLog.sent_by == current_user.id)
    result = await db.execute(q.order_by(SMSLog.created_at.desc()).limit(100))
    logs = result.scalars().all()
    return {"items": [{c.name: getattr(l, c.name) for c in l.__table__.columns} for l in logs]}
