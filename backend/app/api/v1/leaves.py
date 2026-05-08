from datetime import datetime, timezone, date as date_type
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.models.leave import LeaveRequest, LeaveBalance
from app.models.user import User
from app.api.deps import get_current_user, require_level

router = APIRouter(prefix="/leaves", tags=["leaves"])

LEAVE_TYPES = ["casual", "sick", "earned", "unpaid", "maternity", "paternity"]


class LeaveRequestCreate(BaseModel):
    leave_type: str
    from_date: date_type
    to_date: date_type
    reason: str


class LeaveReview(BaseModel):
    status: str  # approved / rejected
    reviewer_note: Optional[str] = None


@router.get("")
async def list_leaves(
    page: int = Query(1, ge=1), limit: int = Query(20, ge=1, le=100),
    status: str = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    q = select(LeaveRequest)
    if current_user.hierarchy_level == 1:
        q = q.where(LeaveRequest.user_id == current_user.id)
    if status:
        q = q.where(LeaveRequest.status == status)
    total = (await db.execute(select(func.count()).select_from(q.subquery()))).scalar_one()
    result = await db.execute(q.order_by(LeaveRequest.created_at.desc()).offset((page - 1) * limit).limit(limit))
    leaves = result.scalars().all()
    items = []
    for l in leaves:
        d = {c.name: getattr(l, c.name) for c in l.__table__.columns}
        u = await db.get(User, l.user_id)
        d["employee_name"] = u.full_name if u else "Unknown"
        items.append(d)
    return {"items": items, "total_count": total, "has_next": (page * limit) < total}


@router.post("", status_code=status.HTTP_201_CREATED)
async def apply_leave(body: LeaveRequestCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    from_d = body.from_date
    to_d = body.to_date
    if to_d < from_d:
        raise HTTPException(status_code=400, detail={"code": "INVALID_DATES", "message": "End date must be after start date"})
    days = (to_d - from_d).days + 1
    leave = LeaveRequest(user_id=current_user.id, leave_type=body.leave_type, from_date=from_d, to_date=to_d, days=days, reason=body.reason)
    db.add(leave)
    await db.commit()
    await db.refresh(leave)
    return {c.name: getattr(leave, c.name) for c in leave.__table__.columns}


@router.post("/{leave_id}/review")
async def review_leave(leave_id: str, body: LeaveReview, current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    leave = await db.get(LeaveRequest, leave_id)
    if not leave:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Leave not found"})
    leave.status = body.status
    leave.reviewed_by = current_user.id
    leave.reviewer_note = body.reviewer_note
    leave.reviewed_at = datetime.now(timezone.utc)
    await db.commit()
    return {"message": f"Leave {body.status}"}


@router.get("/balance")
async def get_leave_balance(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    year = datetime.now().year
    balance = (await db.execute(select(LeaveBalance).where(LeaveBalance.user_id == current_user.id, LeaveBalance.year == year))).scalar_one_or_none()
    if not balance:
        balance = LeaveBalance(user_id=current_user.id, year=year)
        db.add(balance)
        await db.commit()
        await db.refresh(balance)
    return {c.name: getattr(balance, c.name) for c in balance.__table__.columns}


@router.delete("/{leave_id}")
async def cancel_leave(leave_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    leave = await db.get(LeaveRequest, leave_id)
    if not leave:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Leave not found"})
    if leave.user_id != current_user.id and current_user.hierarchy_level < 2:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Access denied"})
    leave.status = "cancelled"
    await db.commit()
    return {"message": "Leave cancelled"}
