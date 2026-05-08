"""Team availability — who is present, on leave, or WFH today."""
from datetime import date
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.user import User
from app.models.attendance import Attendance
from app.models.leave import LeaveRequest
from app.api.deps import require_level

router = APIRouter(prefix="/team-availability", tags=["team-availability"])


@router.get("")
async def get_team_availability(current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    today = date.today()
    users_result = await db.execute(select(User).where(User.is_deleted == 0, User.status == "active"))
    users = users_result.scalars().all()

    availability = []
    for u in users:
        on_leave = (await db.execute(
            select(LeaveRequest).where(LeaveRequest.user_id == u.id, LeaveRequest.status == "approved", LeaveRequest.from_date <= today, LeaveRequest.to_date >= today)
        )).scalar_one_or_none()

        att = (await db.execute(select(Attendance).where(Attendance.user_id == u.id, Attendance.date == today))).scalar_one_or_none()

        if on_leave:
            status = f"on_leave ({on_leave.leave_type})"
        elif att:
            status = att.status
        else:
            status = "unknown"

        availability.append({
            "user_id": u.id, "name": u.full_name, "department": u.department,
            "role": None, "status": status,
            "checked_in": att.check_in is not None if att else False,
            "checked_out": att.check_out is not None if att else False,
            "hours_worked": att.hours_worked if att else None,
        })

    summary = {s: sum(1 for a in availability if s in a["status"]) for s in ["present", "on_leave", "unknown", "work_from_home"]}
    return {"date": str(today), "team": availability, "summary": summary}
