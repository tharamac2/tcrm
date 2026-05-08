import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from app.core.config import settings
from app.tasks.celery_app import celery_app
import structlog

logger = structlog.get_logger()


def get_sync_session() -> Session:
    engine = create_engine(settings.DATABASE_URL_SYNC)
    return Session(engine)


def send_email(to: str, subject: str, body: str) -> None:
    try:
        msg = MIMEMultipart()
        msg["From"] = settings.SMTP_USERNAME
        msg["To"] = to
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "html"))
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.starttls()
            server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            server.sendmail(settings.SMTP_USERNAME, to, msg.as_string())
    except Exception as e:
        logger.error("Failed to send email", to=to, error=str(e))


@celery_app.task(name="app.tasks.email_sender.send_followup_reminders")
def send_followup_reminders() -> None:
    from app.models.lead import Lead
    from app.models.user import User

    session = get_sync_session()
    try:
        now = datetime.now(timezone.utc)
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        today_end = today_start.replace(hour=23, minute=59, second=59)

        leads = session.execute(
            select(Lead).where(
                Lead.is_deleted == 0,
                Lead.next_follow_up >= today_start,
                Lead.next_follow_up <= today_end,
            )
        ).scalars().all()

        telecallers: dict = {}
        for lead in leads:
            if lead.assigned_to:
                if lead.assigned_to not in telecallers:
                    telecallers[lead.assigned_to] = []
                telecallers[lead.assigned_to].append(lead)

        for user_id, user_leads in telecallers.items():
            user = session.get(User, user_id)
            if user:
                names = ", ".join(l.contact_name for l in user_leads[:5])
                body = f"<p>You have {len(user_leads)} follow-up(s) scheduled today: {names}</p>"
                send_email(user.email, f"[{settings.COMPANY_NAME}] Follow-up Reminders", body)
    finally:
        session.close()


@celery_app.task(name="app.tasks.email_sender.send_daily_summary")
def send_daily_summary() -> None:
    from app.models.user import User
    from app.models.role import Role
    from app.models.lead import Lead
    from app.models.deal import Deal

    session = get_sync_session()
    try:
        now = datetime.now(timezone.utc)
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

        high_level_roles = session.execute(select(Role).where(Role.hierarchy_level >= 3)).scalars().all()
        role_ids = [r.id for r in high_level_roles]
        admins = session.execute(select(User).where(User.role_id.in_(role_ids), User.status == "active", User.is_deleted == 0)).scalars().all()

        leads_today = session.execute(select(Lead).where(Lead.is_deleted == 0, Lead.created_at >= today_start)).scalars().count() if False else 0
        total_leads = len(session.execute(select(Lead).where(Lead.is_deleted == 0)).scalars().all())
        total_pipeline = sum(float(d.value) for d in session.execute(select(Deal).where(Deal.is_deleted == 0)).scalars().all())

        body = f"""
        <h2>{settings.COMPANY_NAME} Daily Summary</h2>
        <ul>
            <li>Total leads: {total_leads}</li>
            <li>Pipeline value: {settings.DEFAULT_CURRENCY} {total_pipeline:,.2f}</li>
        </ul>
        """
        for admin in admins:
            send_email(admin.email, f"[{settings.COMPANY_NAME}] Daily Summary", body)
    finally:
        session.close()
