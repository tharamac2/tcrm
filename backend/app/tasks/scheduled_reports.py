"""Scheduled weekly/monthly email reports."""
from datetime import datetime, timezone, timedelta
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import Session
from app.core.config import settings
from app.tasks.celery_app import celery_app


def get_sync_session() -> Session:
    from sqlalchemy import create_engine
    engine = create_engine(settings.DATABASE_URL_SYNC)
    return Session(engine)


@celery_app.task(name="app.tasks.scheduled_reports.send_weekly_report")
def send_weekly_report() -> None:
    """Send weekly summary every Monday at 8 AM IST."""
    from app.models.lead import Lead
    from app.models.deal import Deal
    from app.models.call_log import CallLog
    from app.models.user import User
    from app.models.role import Role
    from app.tasks.email_sender import send_email
    from decimal import Decimal

    session = get_sync_session()
    try:
        now = datetime.now(timezone.utc)
        week_start = now - timedelta(days=7)

        leads_this_week = session.execute(select(func.count(Lead.id)).where(Lead.is_deleted == 0, Lead.created_at >= week_start)).scalar_one()
        calls_this_week = session.execute(select(func.count(CallLog.id)).where(CallLog.called_at >= week_start)).scalar_one()
        revenue_this_week = session.execute(select(func.sum(Deal.amount_received)).where(Deal.is_deleted == 0, Deal.created_at >= week_start)).scalar_one() or Decimal("0")
        converted = session.execute(select(func.count(Lead.id)).where(Lead.is_deleted == 0, Lead.status == "converted", Lead.updated_at >= week_start)).scalar_one()

        high_level_roles = session.execute(select(Role).where(Role.hierarchy_level >= 3)).scalars().all()
        role_ids = [r.id for r in high_level_roles]
        admins = session.execute(select(User).where(User.role_id.in_(role_ids), User.status == "active", User.is_deleted == 0)).scalars().all()

        body = f"""
        <h2>Weekly Summary — {now.strftime('%B %d, %Y')}</h2>
        <table style="border-collapse:collapse;width:100%">
          <tr><td style="padding:8px;border:1px solid #e5e7eb"><strong>New Leads</strong></td><td style="padding:8px;border:1px solid #e5e7eb">{leads_this_week}</td></tr>
          <tr><td style="padding:8px;border:1px solid #e5e7eb"><strong>Calls Made</strong></td><td style="padding:8px;border:1px solid #e5e7eb">{calls_this_week}</td></tr>
          <tr><td style="padding:8px;border:1px solid #e5e7eb"><strong>Revenue Collected</strong></td><td style="padding:8px;border:1px solid #e5e7eb">₹{float(revenue_this_week):,.2f}</td></tr>
          <tr><td style="padding:8px;border:1px solid #e5e7eb"><strong>Leads Converted</strong></td><td style="padding:8px;border:1px solid #e5e7eb">{converted}</td></tr>
        </table>
        <p>Visit <a href="http://localhost:5173/reports">Tharamac CRM Reports</a> for detailed analytics.</p>
        """

        for admin in admins:
            send_email(admin.email, f"[{settings.COMPANY_NAME}] Weekly CRM Summary", body)

    finally:
        session.close()
