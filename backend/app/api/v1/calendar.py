from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.lead import Lead
from app.models.task import Task
from app.models.user import User
from app.api.deps import get_current_user

router = APIRouter(prefix="/calendar", tags=["calendar"])


@router.get("")
async def get_calendar_events(
    start: str = Query(..., description="ISO date string YYYY-MM-DD"),
    end: str = Query(..., description="ISO date string YYYY-MM-DD"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    try:
        start_dt = datetime.fromisoformat(start).replace(tzinfo=timezone.utc)
        end_dt = datetime.fromisoformat(end).replace(hour=23, minute=59, second=59, tzinfo=timezone.utc)
    except ValueError:
        start_dt = datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0)
        end_dt = start_dt.replace(day=28, hour=23, minute=59, second=59)

    events = []

    # Follow-up events from leads
    lead_q = select(Lead).where(
        Lead.is_deleted == 0,
        Lead.next_follow_up >= start_dt,
        Lead.next_follow_up <= end_dt,
    )
    if current_user.hierarchy_level == 1:
        lead_q = lead_q.where(Lead.assigned_to == current_user.id)

    lead_result = await db.execute(lead_q)
    for lead in lead_result.scalars().all():
        events.append({
            "id": f"followup-{lead.id}",
            "type": "follow_up",
            "title": f"Follow-up: {lead.contact_name}",
            "date": lead.next_follow_up.isoformat() if lead.next_follow_up else None,
            "status": lead.status,
            "priority": lead.priority,
            "entity_id": lead.id,
            "entity_type": "lead",
            "color": "#f59e0b",
        })

    # Task due dates
    task_q = select(Task).where(
        Task.is_deleted == 0,
        Task.due_date >= start_dt,
        Task.due_date <= end_dt,
        Task.status != "completed",
    )
    if current_user.hierarchy_level == 1:
        task_q = task_q.where(Task.assigned_to == current_user.id)

    task_result = await db.execute(task_q)
    for task in task_result.scalars().all():
        color_map = {"urgent": "#ef4444", "high": "#f97316", "medium": "#3b82f6", "low": "#10b981"}
        events.append({
            "id": f"task-{task.id}",
            "type": "task",
            "title": f"Task: {task.title}",
            "date": task.due_date.isoformat() if task.due_date else None,
            "status": task.status,
            "priority": task.priority,
            "entity_id": task.id,
            "entity_type": "task",
            "color": color_map.get(task.priority, "#6b7280"),
        })

    events.sort(key=lambda e: e["date"] or "")
    return {"events": events, "total": len(events)}
