from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.core.database import get_db
from app.models.escalation import Escalation
from app.models.user import User
from app.schemas.escalation import (
    EscalationCreate, EscalationAcknowledge, EscalationResolve,
    EscalationOut, EscalationListResponse, EscalationStatsOut,
)
from app.api.deps import get_current_user, require_level

router = APIRouter(prefix="/escalations", tags=["escalations"])


def _build_out(e: Escalation, escalated_to_name: str | None) -> EscalationOut:
    d = {col.name: getattr(e, col.name) for col in e.__table__.columns}
    d["escalated_to_name"] = escalated_to_name
    return EscalationOut(**d)


@router.get("", response_model=EscalationListResponse)
async def list_escalations(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    status: str = Query(None),
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> EscalationListResponse:
    q = select(Escalation)
    if status:
        q = q.where(Escalation.status == status)
    if current_user.hierarchy_level == 2:
        q = q.where(Escalation.escalated_to == current_user.id)
    total = (await db.execute(select(func.count()).select_from(q.subquery()))).scalar_one()
    result = await db.execute(q.order_by(Escalation.created_at.desc()).offset((page - 1) * limit).limit(limit))
    escalations = result.scalars().all()
    items = []
    for e in escalations:
        name = None
        if e.escalated_to:
            u = await db.get(User, e.escalated_to)
            if u:
                name = u.full_name
        items.append(_build_out(e, name))
    return EscalationListResponse(items=items, total_count=total, has_next=(page * limit) < total)


@router.post("", response_model=EscalationOut, status_code=status.HTTP_201_CREATED)
async def create_escalation(
    body: EscalationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> EscalationOut:
    escalation = Escalation(
        type=body.type,
        source_entity=body.source_entity,
        source_id=body.source_id,
        current_level=current_user.hierarchy_level,
        escalated_from=current_user.id,
        escalated_to=current_user.manager_id,
        notes=body.notes,
    )
    db.add(escalation)
    await db.commit()
    await db.refresh(escalation)
    return _build_out(escalation, None)


@router.get("/stats", response_model=EscalationStatsOut)
async def get_escalation_stats(
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> EscalationStatsOut:
    rows = await db.execute(select(Escalation.status, func.count(Escalation.id)).group_by(Escalation.status))
    status_map: dict = {"open": 0, "acknowledged": 0, "resolved": 0}
    total = 0
    for s, cnt in rows.all():
        if s in status_map:
            status_map[s] = cnt
        total += cnt
    type_rows = await db.execute(select(Escalation.type, func.count(Escalation.id)).group_by(Escalation.type))
    by_type = {t: cnt for t, cnt in type_rows.all()}
    return EscalationStatsOut(**status_map, total=total, by_type=by_type)


@router.get("/{escalation_id}", response_model=EscalationOut)
async def get_escalation(
    escalation_id: str,
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> EscalationOut:
    e = await db.get(Escalation, escalation_id)
    if e is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Escalation not found"})
    return _build_out(e, None)


@router.patch("/{escalation_id}/acknowledge")
async def acknowledge_escalation(
    escalation_id: str,
    body: EscalationAcknowledge,
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    e = await db.get(Escalation, escalation_id)
    if e is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Escalation not found"})
    e.status = "acknowledged"
    if body.notes:
        e.notes = body.notes
    await db.commit()
    return {"message": "Acknowledged"}


@router.patch("/{escalation_id}/resolve")
async def resolve_escalation(
    escalation_id: str,
    body: EscalationResolve,
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    e = await db.get(Escalation, escalation_id)
    if e is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Escalation not found"})
    e.status = "resolved"
    e.resolved_at = datetime.now(timezone.utc)
    if body.notes:
        e.notes = body.notes
    await db.commit()
    return {"message": "Resolved"}
