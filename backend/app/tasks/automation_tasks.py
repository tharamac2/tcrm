"""Automation Celery tasks: auto follow-ups, SLA breach alerts, birthday reminders, recurring deals."""
from datetime import datetime, timezone, timedelta, date
from sqlalchemy import create_engine, select, update
from sqlalchemy.orm import Session
from app.core.config import settings
from app.tasks.celery_app import celery_app


def get_sync_session() -> Session:
    engine = create_engine(settings.DATABASE_URL_SYNC)
    return Session(engine)


@celery_app.task(name="app.tasks.automation_tasks.create_auto_followup_tasks")
def create_auto_followup_tasks() -> None:
    """Create follow-up tasks automatically for leads with follow-up due today but no pending task."""
    from app.models.lead import Lead
    from app.models.task import Task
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
                Lead.assigned_to.isnot(None),
            )
        ).scalars().all()

        for lead in leads:
            existing = session.execute(
                select(Task).where(
                    Task.related_lead_id == lead.id,
                    Task.status.in_(["pending", "in_progress"]),
                    Task.category == "follow_up",
                    Task.is_deleted == 0,
                )
            ).scalar_one_or_none()

            if existing is None:
                manager = session.execute(
                    select(User).where(User.id == lead.assigned_to)
                ).scalar_one_or_none()
                assigned_by = manager.manager_id if manager and manager.manager_id else lead.assigned_to

                task = Task(
                    title=f"Auto Follow-up: {lead.contact_name}",
                    category="follow_up",
                    assigned_to=lead.assigned_to,
                    assigned_by=assigned_by or lead.assigned_to,
                    due_date=lead.next_follow_up,
                    priority="medium",
                    related_lead_id=lead.id,
                    description=f"Automated follow-up task for lead {lead.contact_name}",
                )
                session.add(task)

        session.commit()
    finally:
        session.close()


@celery_app.task(name="app.tasks.automation_tasks.check_sla_breaches")
def check_sla_breaches() -> None:
    """Alert managers when leads haven't been contacted within SLA hours."""
    from app.models.lead import Lead
    from app.models.notification import Notification
    from app.models.user import User

    session = get_sync_session()
    try:
        sla_hours = settings.ESCALATION_SLA_HOURS
        cutoff = datetime.now(timezone.utc) - timedelta(hours=sla_hours)

        uncontacted = session.execute(
            select(Lead).where(
                Lead.is_deleted == 0,
                Lead.status == "new",
                Lead.created_at <= cutoff,
                Lead.last_contacted.is_(None),
                Lead.assigned_to.isnot(None),
            )
        ).scalars().all()

        for lead in uncontacted:
            user = session.get(User, lead.assigned_to)
            if user and user.manager_id:
                existing_notif = session.execute(
                    select(Notification).where(
                        Notification.user_id == user.manager_id,
                        Notification.link_entity_id == lead.id,
                        Notification.type == "escalation",
                    )
                ).scalar_one_or_none()

                if not existing_notif:
                    notif = Notification(
                        user_id=user.manager_id,
                        title="SLA Breach Alert",
                        body=f"Lead '{lead.contact_name}' has not been contacted for {sla_hours}+ hours.",
                        type="escalation",
                        link_entity_type="lead",
                        link_entity_id=lead.id,
                    )
                    session.add(notif)

        session.commit()
    finally:
        session.close()


@celery_app.task(name="app.tasks.automation_tasks.send_birthday_reminders")
def send_birthday_reminders() -> None:
    """Placeholder for birthday/anniversary reminders. Requires date_of_birth field on contacts."""
    pass


@celery_app.task(name="app.tasks.automation_tasks.process_recurring_deals")
def process_recurring_deals() -> None:
    """Check recurring deals and create new deal records when billing date arrives."""
    from app.models.recurring_deal import RecurringDeal
    from app.models.deal import Deal

    session = get_sync_session()
    try:
        today = date.today()
        due = session.execute(
            select(RecurringDeal).where(
                RecurringDeal.status == "active",
                RecurringDeal.next_billing <= today,
            )
        ).scalars().all()

        for rd in due:
            deal = Deal(
                title=f"{rd.title} - {today.strftime('%b %Y')}",
                lead_id=rd.lead_id,
                stage="invoiced",
                value=rd.amount,
                currency=rd.currency,
                payment_status="pending",
                owner_id=rd.owner_id,
                description=f"Auto-generated from recurring deal: {rd.id}",
            )
            session.add(deal)
            rd.times_billed += 1

            from datetime import timedelta as td
            if rd.frequency == "monthly":
                nb = rd.next_billing.replace(month=rd.next_billing.month % 12 + 1, year=rd.next_billing.year + (1 if rd.next_billing.month == 12 else 0))
            elif rd.frequency == "quarterly":
                nb = rd.next_billing + td(days=91)
            elif rd.frequency == "semi_annual":
                nb = rd.next_billing + td(days=182)
            else:
                nb = rd.next_billing.replace(year=rd.next_billing.year + 1)

            rd.next_billing = nb
            if rd.end_date and nb > rd.end_date:
                rd.status = "completed"

        session.commit()
    finally:
        session.close()
