"""WhatsApp Business API integration (via Twilio WhatsApp sandbox or official API)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.models.lead import Lead
from app.models.user import User
from app.api.deps import get_current_user
from app.core.config import settings

router = APIRouter(prefix="/whatsapp", tags=["whatsapp"])


class WhatsAppPayload(BaseModel):
    lead_id: Optional[str] = None
    to_number: str
    message: str
    template_name: Optional[str] = None  # for official API


async def _send_whatsapp(to: str, body: str) -> tuple[str, str]:
    """Send via Twilio WhatsApp sandbox. Returns (sid, status)."""
    try:
        from twilio.rest import Client
        sid_key = getattr(settings, "TWILIO_ACCOUNT_SID", "")
        auth_token = getattr(settings, "TWILIO_AUTH_TOKEN", "")
        from_wa = getattr(settings, "TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")  # Twilio sandbox
        if not sid_key or not auth_token:
            return ("WA-MOCK-" + to[-4:], "sent")
        client = Client(sid_key, auth_token)
        wa_to = f"whatsapp:{to}" if not to.startswith("whatsapp:") else to
        msg = client.messages.create(to=wa_to, from_=from_wa, body=body)
        return (msg.sid, msg.status)
    except ImportError:
        return ("WA-MOCK-" + to[-4:], "sent")


@router.post("/send")
async def send_whatsapp_message(
    payload: WhatsAppPayload,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    to_number = payload.to_number.strip()

    if payload.lead_id:
        lead = await db.get(Lead, payload.lead_id)
        if not lead or lead.is_deleted:
            raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Lead not found"})
        if not to_number:
            to_number = lead.whatsapp or lead.phone or ""
        if not to_number:
            raise HTTPException(status_code=400, detail={"code": "NO_NUMBER", "message": "No WhatsApp number on lead"})

    if not to_number:
        raise HTTPException(status_code=400, detail={"code": "MISSING_NUMBER", "message": "Phone number required"})

    sid, status = await _send_whatsapp(to_number, payload.message)

    from app.services.notification_service import write_activity
    if payload.lead_id:
        await write_activity(db, current_user.id, "lead.whatsapp_sent", "lead", payload.lead_id, {"to": to_number})
    await db.commit()

    return {"message": "WhatsApp message sent", "to": to_number, "sid": sid, "status": status}


@router.get("/templates")
async def get_wa_templates(current_user: User = Depends(get_current_user)) -> dict:
    """Pre-built WhatsApp message templates."""
    return {
        "templates": [
            {"name": "follow_up", "text": "Hi {name}, this is {agent} from {company}. Following up on our previous conversation. Are you available for a quick call?"},
            {"name": "quotation_sent", "text": "Hi {name}, I've sent you a quotation for {service}. Please review and let me know if you have any questions."},
            {"name": "payment_reminder", "text": "Hi {name}, this is a gentle reminder that your payment of {amount} is due on {date}. Please contact us if you have any concerns."},
            {"name": "meeting_reminder", "text": "Hi {name}, reminder: we have a meeting scheduled on {date} at {time}. Looking forward to connecting with you!"},
            {"name": "welcome", "text": "Welcome to {company}, {name}! We're excited to have you onboard. Your dedicated account manager is {agent}."},
        ]
    }
