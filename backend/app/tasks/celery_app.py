from celery import Celery
from celery.schedules import crontab
from app.core.config import settings

celery_app = Celery(
    "tharamac_crm",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.tasks.escalation_checker", "app.tasks.email_sender", "app.tasks.automation_tasks", "app.tasks.scheduled_reports"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)

celery_app.conf.beat_schedule = {
    "check-escalations-every-15-min": {
        "task": "app.tasks.escalation_checker.check_escalations",
        "schedule": crontab(minute="*/15"),
    },
    "mark-overdue-tasks-daily": {
        "task": "app.tasks.escalation_checker.mark_overdue_tasks",
        "schedule": crontab(hour=0, minute=0),
    },
    "send-followup-reminders-daily": {
        "task": "app.tasks.email_sender.send_followup_reminders",
        "schedule": crontab(hour=3, minute=30),
    },
    "send-daily-summary": {
        "task": "app.tasks.email_sender.send_daily_summary",
        "schedule": crontab(hour=12, minute=30),
    },
    "auto-followup-tasks-daily": {
        "task": "app.tasks.automation_tasks.create_auto_followup_tasks",
        "schedule": crontab(hour=8, minute=0),
    },
    "sla-breach-checker-hourly": {
        "task": "app.tasks.automation_tasks.check_sla_breaches",
        "schedule": crontab(minute=0),
    },
    "birthday-reminders-daily": {
        "task": "app.tasks.automation_tasks.send_birthday_reminders",
        "schedule": crontab(hour=9, minute=0),
    },
    "recurring-deals-daily": {
        "task": "app.tasks.automation_tasks.process_recurring_deals",
        "schedule": crontab(hour=1, minute=0),
    },
    "weekly-report-monday": {
        "task": "app.tasks.scheduled_reports.send_weekly_report",
        "schedule": crontab(hour=2, minute=30, day_of_week=1),  # Monday 8AM IST = 2:30 UTC
    },
}
