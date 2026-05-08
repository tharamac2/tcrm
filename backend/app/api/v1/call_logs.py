from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.core.database import get_db
from app.models.call_log import CallLog
from app.models.user import User
from app.models.lead import Lead
from app.schemas.call_log import CallLogCreate, CallLogUpdate, CallLogOut, CallLogListResponse, CallLogStatsResponse
from app.api.deps import get_current_user, require_level
from app.services.notification_service import write_activity

router = APIRouter(prefix="/call-logs", tags=["call-logs"])


@router.get("", response_model=CallLogListResponse)
async def list_call_logs(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CallLogListResponse:
    q = select(CallLog)
    if current_user.hierarchy_level == 1:
        q = q.where(CallLog.telecaller_id == current_user.id)
    count_result = await db.execute(select(func.count()).select_from(q.subquery()))
    total = count_result.scalar_one()
    result = await db.execute(q.order_by(CallLog.called_at.desc()).offset((page - 1) * limit).limit(limit))
    logs = result.scalars().all()
    items = []
    for log in logs:
        d = {c.name: getattr(log, c.name) for c in log.__table__.columns}
        d["telecaller_name"] = None
        d["lead_contact_name"] = None
        u = await db.get(User, log.telecaller_id)
        if u:
            d["telecaller_name"] = u.full_name
        lead = await db.get(Lead, log.lead_id)
        if lead:
            d["lead_contact_name"] = lead.contact_name
        items.append(CallLogOut(**d))
    return CallLogListResponse(items=items, total_count=total, has_next=(page * limit) < total)


@router.post("", response_model=CallLogOut, status_code=status.HTTP_201_CREATED)
async def create_call_log(
    body: CallLogCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CallLogOut:
    lead = await db.get(Lead, body.lead_id)
    if lead is None or lead.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Lead not found"})
    log = CallLog(**body.model_dump(), telecaller_id=current_user.id)
    db.add(log)
    from datetime import datetime, timezone
    lead.last_contacted = datetime.now(timezone.utc)
    await db.flush()
    await write_activity(db, current_user.id, "call_log.create", "call_log", log.id, {"lead_id": log.lead_id, "outcome": log.outcome})
    await db.commit()
    await db.refresh(log)
    d = {c.name: getattr(log, c.name) for c in log.__table__.columns}
    d["telecaller_name"] = current_user.full_name
    d["lead_contact_name"] = lead.contact_name
    return CallLogOut(**d)


@router.get("/stats", response_model=CallLogStatsResponse)
async def get_call_log_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CallLogStatsResponse:
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = today_start - timedelta(days=now.weekday())
    month_start = today_start.replace(day=1)

    q_base = select(func.count(CallLog.id))
    if current_user.hierarchy_level == 1:
        q_base = q_base.where(CallLog.telecaller_id == current_user.id)

    today = (await db.execute(q_base.where(CallLog.called_at >= today_start))).scalar_one()
    week = (await db.execute(q_base.where(CallLog.called_at >= week_start))).scalar_one()
    month = (await db.execute(q_base.where(CallLog.called_at >= month_start))).scalar_one()

    outcomes_q = select(CallLog.outcome, func.count(CallLog.id)).group_by(CallLog.outcome)
    if current_user.hierarchy_level == 1:
        outcomes_q = outcomes_q.where(CallLog.telecaller_id == current_user.id)
    outcomes_result = await db.execute(outcomes_q)
    outcomes = {row[0]: row[1] for row in outcomes_result.all()}

    return CallLogStatsResponse(today=today, this_week=week, this_month=month, outcomes=outcomes)


@router.get("/{log_id}", response_model=CallLogOut)
async def get_call_log(
    log_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CallLogOut:
    log = await db.get(CallLog, log_id)
    if log is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Call log not found"})
    if current_user.hierarchy_level == 1 and log.telecaller_id != current_user.id:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Access denied"})
    d = {c.name: getattr(log, c.name) for c in log.__table__.columns}
    d["telecaller_name"] = None
    d["lead_contact_name"] = None
    return CallLogOut(**d)


@router.put("/{log_id}", response_model=CallLogOut)
async def update_call_log(
    log_id: str,
    body: CallLogUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CallLogOut:
    log = await db.get(CallLog, log_id)
    if log is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Call log not found"})
    if current_user.hierarchy_level == 1:
        if log.telecaller_id != current_user.id:
            raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Access denied"})
        elapsed = datetime.now(timezone.utc) - log.created_at.replace(tzinfo=timezone.utc)
        if elapsed.total_seconds() > 1800:
            raise HTTPException(status_code=403, detail={"code": "EDIT_WINDOW_EXPIRED", "message": "Edit window of 30 minutes has passed"})
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(log, field, value)
    await db.commit()
    await db.refresh(log)
    d = {c.name: getattr(log, c.name) for c in log.__table__.columns}
    d["telecaller_name"] = None
    d["lead_contact_name"] = None
    return CallLogOut(**d)
