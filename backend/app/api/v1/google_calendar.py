"""Google Calendar sync — generates .ics files for follow-ups and meetings."""
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.lead import Lead
from app.models.task import Task
from app.models.video_call import VideoCallSchedule
from app.models.user import User
from app.api.deps import get_current_user

router = APIRouter(prefix="/calendar-sync", tags=["calendar-sync"])


def _ics_header() -> str:
    return "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Tharamac CRM//EN\r\nCALSCALE:GREGORIAN\r\nMETHOD:PUBLISH\r\n"


def _ics_event(uid: str, summary: str, description: str, dtstart: datetime, duration_minutes: int = 30) -> str:
    fmt = "%Y%m%dT%H%M%SZ"
    dtend = dtstart + timedelta(minutes=duration_minutes)
    return (
        f"BEGIN:VEVENT\r\n"
        f"UID:{uid}@tharamac.crm\r\n"
        f"SUMMARY:{summary}\r\n"
        f"DESCRIPTION:{description}\r\n"
        f"DTSTART:{dtstart.strftime(fmt)}\r\n"
        f"DTEND:{dtend.strftime(fmt)}\r\n"
        f"END:VEVENT\r\n"
    )


@router.get("/export.ics")
async def export_calendar_ics(
    include_followups: bool = Query(True),
    include_tasks: bool = Query(True),
    include_meetings: bool = Query(True),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    ics = _ics_header()
    now = datetime.now(timezone.utc)

    if include_followups:
        result = await db.execute(select(Lead).where(Lead.is_deleted == 0, Lead.assigned_to == current_user.id, Lead.next_follow_up >= now))
        for lead in result.scalars().all():
            fu = lead.next_follow_up
            if fu.tzinfo is None:
                fu = fu.replace(tzinfo=timezone.utc)
            ics += _ics_event(f"followup-{lead.id}", f"Follow-up: {lead.contact_name}", f"Company: {lead.company_name or 'N/A'}\nStatus: {lead.status}", fu)

    if include_tasks:
        result = await db.execute(select(Task).where(Task.is_deleted == 0, Task.assigned_to == current_user.id, Task.due_date >= now, Task.status != "completed"))
        for task in result.scalars().all():
            due = task.due_date
            if due.tzinfo is None:
                due = due.replace(tzinfo=timezone.utc)
            ics += _ics_event(f"task-{task.id}", f"Task: {task.title}", f"Priority: {task.priority}\nCategory: {task.category}", due)

    if include_meetings:
        result = await db.execute(select(VideoCallSchedule).where(VideoCallSchedule.host_id == current_user.id, VideoCallSchedule.status == "scheduled", VideoCallSchedule.scheduled_at >= now))
        for meeting in result.scalars().all():
            sa = meeting.scheduled_at
            if sa.tzinfo is None:
                sa = sa.replace(tzinfo=timezone.utc)
            link_desc = f"Join: {meeting.meeting_link}" if meeting.meeting_link else ""
            ics += _ics_event(f"meeting-{meeting.id}", meeting.title, f"Platform: {meeting.platform}\n{link_desc}", sa, meeting.duration_minutes)

    ics += "END:VCALENDAR\r\n"
    return Response(content=ics, media_type="text/calendar", headers={"Content-Disposition": "attachment; filename=tharamac_crm.ics"})


@router.get("/gcal-link")
async def get_google_calendar_link(
    title: str = Query(...),
    start: str = Query(...),
    duration_minutes: int = Query(30),
    description: str = Query(""),
    current_user: User = Depends(get_current_user),
) -> dict:
    from urllib.parse import urlencode, quote
    from datetime import datetime
    try:
        start_dt = datetime.fromisoformat(start)
        end_dt = start_dt + timedelta(minutes=duration_minutes)
        fmt = "%Y%m%dT%H%M%SZ"
        params = {"action": "TEMPLATE", "text": title, "dates": f"{start_dt.strftime(fmt)}/{end_dt.strftime(fmt)}", "details": description}
        url = "https://calendar.google.com/calendar/render?" + urlencode(params)
        return {"url": url}
    except Exception:
        return {"url": "", "error": "Invalid date format"}
