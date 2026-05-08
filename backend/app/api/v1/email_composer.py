"""Send email directly to a lead from the CRM."""
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from app.core.config import settings
from app.core.database import get_db
from app.models.lead import Lead
from app.models.user import User
from app.api.deps import get_current_user
from app.services.notification_service import write_activity
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/email", tags=["email"])


class EmailPayload(BaseModel):
    lead_id: str
    subject: str
    body: str
    is_html: bool = False


@router.post("/send")
async def send_email_to_lead(
    payload: EmailPayload,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    lead = await db.get(Lead, payload.lead_id)
    if not lead or lead.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Lead not found"})
    if not lead.email:
        raise HTTPException(status_code=400, detail={"code": "NO_EMAIL", "message": "Lead has no email address"})

    try:
        msg = MIMEMultipart("alternative")
        msg["From"] = f"{settings.COMPANY_NAME} <{settings.SMTP_USERNAME}>"
        msg["To"] = lead.email
        msg["Subject"] = payload.subject
        content_type = "html" if payload.is_html else "plain"
        msg.attach(MIMEText(payload.body, content_type))

        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            server.ehlo()
            server.starttls()
            server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            server.sendmail(settings.SMTP_USERNAME, lead.email, msg.as_string())

        await write_activity(db, current_user.id, "lead.email_sent", "lead", lead.id, {"subject": payload.subject, "to": lead.email})
        await db.commit()
        return {"message": "Email sent successfully", "to": lead.email}

    except smtplib.SMTPAuthenticationError:
        raise HTTPException(status_code=503, detail={"code": "SMTP_AUTH_ERROR", "message": "SMTP authentication failed — check SMTP credentials in settings"})
    except Exception as e:
        raise HTTPException(status_code=503, detail={"code": "EMAIL_FAILED", "message": f"Failed to send email: {str(e)}"})


@router.post("/preview")
async def preview_email(payload: EmailPayload, current_user: User = Depends(get_current_user)) -> dict:
    """Returns a preview without actually sending."""
    return {
        "to": "lead@example.com",
        "subject": payload.subject,
        "body": payload.body,
        "is_html": payload.is_html,
    }
