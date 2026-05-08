from datetime import datetime, timezone, date as date_type
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.models.attendance import Attendance
from app.models.user import User
from app.api.deps import get_current_user, require_level

router = APIRouter(prefix="/attendance", tags=["attendance"])


class CheckIn(BaseModel):
    notes: Optional[str] = None
    status: str = "present"


class CheckOut(BaseModel):
    notes: Optional[str] = None


@router.post("/check-in", status_code=status.HTTP_201_CREATED)
async def check_in(body: CheckIn, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    today = date_type.today()
    existing = (await db.execute(select(Attendance).where(Attendance.user_id == current_user.id, Attendance.date == today))).scalar_one_or_none()
    if existing and existing.check_in:
        raise HTTPException(status_code=400, detail={"code": "ALREADY_CHECKED_IN", "message": "Already checked in today"})
    now = datetime.now(timezone.utc)
    if existing:
        existing.check_in = now
        existing.status = body.status
    else:
        att = Attendance(user_id=current_user.id, date=today, check_in=now, status=body.status, notes=body.notes)
        db.add(att)
    await db.commit()
    return {"message": "Checked in", "time": now.isoformat()}


@router.post("/check-out")
async def check_out(body: CheckOut, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    today = date_type.today()
    att = (await db.execute(select(Attendance).where(Attendance.user_id == current_user.id, Attendance.date == today))).scalar_one_or_none()
    if not att or not att.check_in:
        raise HTTPException(status_code=400, detail={"code": "NOT_CHECKED_IN", "message": "Not checked in yet"})
    now = datetime.now(timezone.utc)
    att.check_out = now
    ci = att.check_in
    if ci.tzinfo is None:
        ci = ci.replace(tzinfo=timezone.utc)
    att.hours_worked = round((now - ci).seconds / 3600, 2)
    await db.commit()
    return {"message": "Checked out", "hours_worked": att.hours_worked}


@router.get("/today")
async def today_status(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    today = date_type.today()
    att = (await db.execute(select(Attendance).where(Attendance.user_id == current_user.id, Attendance.date == today))).scalar_one_or_none()
    if not att:
        return {"checked_in": False, "checked_out": False, "status": "absent", "hours_worked": None}
    return {"checked_in": att.check_in is not None, "checked_out": att.check_out is not None, "status": att.status, "hours_worked": att.hours_worked, "check_in": att.check_in, "check_out": att.check_out}


@router.get("")
async def list_attendance(
    user_id: str = Query(None),
    start_date: str = Query(None),
    end_date: str = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(30, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    q = select(Attendance)
    target_id = user_id if user_id and current_user.hierarchy_level >= 2 else current_user.id
    q = q.where(Attendance.user_id == target_id)
    if start_date:
        q = q.where(Attendance.date >= start_date)
    if end_date:
        q = q.where(Attendance.date <= end_date)
    total = (await db.execute(select(func.count()).select_from(q.subquery()))).scalar_one()
    result = await db.execute(q.order_by(Attendance.date.desc()).offset((page - 1) * limit).limit(limit))
    records = result.scalars().all()
    return {"items": [{c.name: getattr(r, c.name) for c in r.__table__.columns} for r in records], "total_count": total}
