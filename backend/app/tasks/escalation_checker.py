from datetime import datetime, timezone
from sqlalchemy import create_engine, select, update
from sqlalchemy.orm import Session
from app.core.config import settings
from app.tasks.celery_app import celery_app


def get_sync_session() -> Session:
    engine = create_engine(settings.DATABASE_URL_SYNC)
    return Session(engine)


@celery_app.task(name="app.tasks.escalation_checker.check_escalations")
def check_escalations() -> None:
    from app.models.lead import Lead
    from app.models.deal import Deal
    from app.models.escalation import Escalation
    from datetime import date

    session = get_sync_session()
    try:
        now = datetime.now(timezone.utc)
        today = date.today()

        missed_leads = session.execute(
            select(Lead).where(
                Lead.is_deleted == 0,
                Lead.next_follow_up < now,
                Lead.status.in_(["new", "contacted", "interested"]),
            )
        ).scalars().all()

        for lead in missed_leads:
            existing = session.execute(
                select(Escalation).where(
                    Escalation.source_entity == "lead",
                    Escalation.source_id == lead.id,
                    Escalation.type == "missed_followup",
                    Escalation.status == "open",
                )
            ).scalar_one_or_none()
            if existing is None:
                esc = Escalation(
                    type="missed_followup",
                    source_entity="lead",
                    source_id=lead.id,
                    current_level=1,
                    escalated_from=lead.assigned_to,
                    escalated_to=None,
                )
                session.add(esc)

        overdue_deals = session.execute(
            select(Deal).where(
                Deal.is_deleted == 0,
                Deal.payment_status.in_(["pending", "partial"]),
                Deal.payment_due_date < today,
            )
        ).scalars().all()

        for deal in overdue_deals:
            existing = session.execute(
                select(Escalation).where(
                    Escalation.source_entity == "deal",
                    Escalation.source_id == deal.id,
                    Escalation.type == "overdue_payment",
                    Escalation.status == "open",
                )
            ).scalar_one_or_none()
            if existing is None:
                esc = Escalation(
                    type="overdue_payment",
                    source_entity="deal",
                    source_id=deal.id,
                    current_level=2,
                    escalated_from=deal.owner_id,
                    escalated_to=None,
                )
                session.add(esc)

        session.commit()
    finally:
        session.close()


@celery_app.task(name="app.tasks.escalation_checker.mark_overdue_tasks")
def mark_overdue_tasks() -> None:
    from app.models.task import Task

    session = get_sync_session()
    try:
        now = datetime.now(timezone.utc)
        session.execute(
            update(Task).where(
                Task.is_deleted == 0,
                Task.due_date < now,
                Task.status.in_(["pending", "in_progress"]),
            ).values(status="overdue")
        )
        session.commit()
    finally:
        session.close()
