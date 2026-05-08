from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload
from app.core.database import get_db
from app.services.lead_scoring_service import calculate_lead_score
from app.models.lead import Lead
from app.models.user import User
from app.models.activity_log import ActivityLog
from app.schemas.lead import (
    LeadCreate, LeadUpdate, LeadStatusUpdate, LeadAssign, LeadFollowUp,
    LeadOut, LeadListResponse, LeadStatsResponse,
)
from app.api.deps import get_current_user, require_level
from app.services.notification_service import write_activity

router = APIRouter(prefix="/leads", tags=["leads"])


def _apply_scope(q, current_user: User):
    if current_user.hierarchy_level >= 3:
        return q
    if current_user.hierarchy_level == 2:
        return q  # will be filtered by subordinates later if needed
    return q.where(Lead.assigned_to == current_user.id)


@router.get("", response_model=LeadListResponse)
async def list_leads(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    status: str = Query(None),
    source: str = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> LeadListResponse:
    q = select(Lead).where(Lead.is_deleted == 0)
    if current_user.hierarchy_level == 1:
        q = q.where(Lead.assigned_to == current_user.id)
    if status:
        q = q.where(Lead.status == status)
    if source:
        q = q.where(Lead.source == source)
    count_result = await db.execute(select(func.count()).select_from(q.subquery()))
    total = count_result.scalar_one()
    result = await db.execute(q.order_by(Lead.created_at.desc()).offset((page - 1) * limit).limit(limit))
    leads = result.scalars().all()
    items = []
    for lead in leads:
        lead_dict = {c.name: getattr(lead, c.name) for c in lead.__table__.columns}
        lead_dict["assignee_name"] = None
        lead_dict["campaign_name"] = None
        if lead.assigned_to:
            u = await db.get(User, lead.assigned_to)
            if u:
                lead_dict["assignee_name"] = u.full_name
        from app.models.campaign import Campaign
        if lead.campaign_id:
            c = await db.get(Campaign, lead.campaign_id)
            if c:
                lead_dict["campaign_name"] = c.name
        items.append(LeadOut(**lead_dict))
    return LeadListResponse(items=items, total_count=total, has_next=(page * limit) < total)


@router.post("", response_model=LeadOut, status_code=status.HTTP_201_CREATED)
async def create_lead(
    body: LeadCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> LeadOut:
    data = body.model_dump()
    if not data.get("assigned_to"):
        data["assigned_to"] = current_user.id
    data["created_by"] = current_user.id
    lead = Lead(**data)
    db.add(lead)
    await db.flush()
    await write_activity(db, current_user.id, "lead.create", "lead", lead.id, {"contact": lead.contact_name})
    await db.commit()
    lead_dict = {c.name: getattr(lead, c.name) for c in lead.__table__.columns}
    lead_dict["assignee_name"] = None
    lead_dict["campaign_name"] = None
    return LeadOut(**lead_dict)


@router.get("/stats", response_model=LeadStatsResponse)
async def get_lead_stats(
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> LeadStatsResponse:
    q = select(Lead.status, func.count(Lead.id)).where(Lead.is_deleted == 0).group_by(Lead.status)
    result = await db.execute(q)
    rows = result.all()
    stats: dict = {"new": 0, "contacted": 0, "interested": 0, "not_interested": 0, "converted": 0, "lost": 0, "total": 0}
    for row in rows:
        s, cnt = row
        if s in stats:
            stats[s] = cnt
        stats["total"] += cnt
    return LeadStatsResponse(**stats)


@router.get("/search", response_model=LeadListResponse)
async def search_leads(
    q: str = Query("", min_length=1),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> LeadListResponse:
    like = f"%{q}%"
    query = select(Lead).where(
        Lead.is_deleted == 0,
        or_(
            Lead.contact_name.ilike(like),
            Lead.email.ilike(like),
            Lead.phone.ilike(like),
            Lead.company_name.ilike(like),
        )
    )
    if current_user.hierarchy_level == 1:
        query = query.where(Lead.assigned_to == current_user.id)
    count_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = count_result.scalar_one()
    result = await db.execute(query.offset((page - 1) * limit).limit(limit))
    leads = result.scalars().all()
    items = [LeadOut(**{c.name: getattr(l, c.name) for c in l.__table__.columns}, assignee_name=None, campaign_name=None) for l in leads]
    return LeadListResponse(items=items, total_count=total, has_next=(page * limit) < total)


@router.get("/{lead_id}", response_model=LeadOut)
async def get_lead(
    lead_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> LeadOut:
    result = await db.execute(select(Lead).where(Lead.id == lead_id, Lead.is_deleted == 0))
    lead = result.scalar_one_or_none()
    if lead is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Lead not found"})
    if current_user.hierarchy_level == 1 and lead.assigned_to != current_user.id:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Access denied"})
    lead_dict = {c.name: getattr(lead, c.name) for c in lead.__table__.columns}
    lead_dict["assignee_name"] = None
    lead_dict["campaign_name"] = None
    if lead.assigned_to:
        u = await db.get(User, lead.assigned_to)
        if u:
            lead_dict["assignee_name"] = u.full_name
    from app.models.campaign import Campaign
    if lead.campaign_id:
        c = await db.get(Campaign, lead.campaign_id)
        if c:
            lead_dict["campaign_name"] = c.name
    return LeadOut(**lead_dict)


@router.put("/{lead_id}", response_model=LeadOut)
async def update_lead(
    lead_id: str,
    body: LeadUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> LeadOut:
    result = await db.execute(select(Lead).where(Lead.id == lead_id, Lead.is_deleted == 0))
    lead = result.scalar_one_or_none()
    if lead is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Lead not found"})
    if current_user.hierarchy_level == 1 and lead.assigned_to != current_user.id:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Access denied"})
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(lead, field, value)
    await write_activity(db, current_user.id, "lead.update", "lead", lead.id, {})
    await db.commit()
    await db.refresh(lead)
    lead_dict = {c.name: getattr(lead, c.name) for c in lead.__table__.columns}
    lead_dict["assignee_name"] = None
    lead_dict["campaign_name"] = None
    return LeadOut(**lead_dict)


@router.delete("/{lead_id}")
async def delete_lead(
    lead_id: str,
    current_user: User = Depends(require_level(3)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(select(Lead).where(Lead.id == lead_id, Lead.is_deleted == 0))
    lead = result.scalar_one_or_none()
    if lead is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Lead not found"})
    lead.is_deleted = 1
    await write_activity(db, current_user.id, "lead.delete", "lead", lead.id, {})
    await db.commit()
    return {"message": "Lead deleted"}


@router.patch("/{lead_id}/status")
async def update_lead_status(
    lead_id: str,
    body: LeadStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(select(Lead).where(Lead.id == lead_id, Lead.is_deleted == 0))
    lead = result.scalar_one_or_none()
    if lead is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Lead not found"})
    if current_user.hierarchy_level == 1 and lead.assigned_to != current_user.id:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Access denied"})
    lead.status = body.status
    await write_activity(db, current_user.id, "lead.status_change", "lead", lead.id, {"status": body.status})
    await db.commit()
    return {"message": "Status updated"}


@router.post("/{lead_id}/assign")
async def assign_lead(
    lead_id: str,
    body: LeadAssign,
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(select(Lead).where(Lead.id == lead_id, Lead.is_deleted == 0))
    lead = result.scalar_one_or_none()
    if lead is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Lead not found"})
    lead.assigned_to = body.user_id
    await write_activity(db, current_user.id, "lead.assign", "lead", lead.id, {"assigned_to": body.user_id})
    await db.commit()
    return {"message": "Lead assigned"}


@router.post("/{lead_id}/follow-up")
async def schedule_follow_up(
    lead_id: str,
    body: LeadFollowUp,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(select(Lead).where(Lead.id == lead_id, Lead.is_deleted == 0))
    lead = result.scalar_one_or_none()
    if lead is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Lead not found"})
    if current_user.hierarchy_level == 1 and lead.assigned_to != current_user.id:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Access denied"})
    lead.next_follow_up = body.follow_up_at
    await db.commit()
    return {"message": "Follow-up scheduled"}


@router.get("/{lead_id}/call-logs")
async def get_lead_call_logs(
    lead_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    from app.models.call_log import CallLog
    result = await db.execute(select(Lead).where(Lead.id == lead_id, Lead.is_deleted == 0))
    lead = result.scalar_one_or_none()
    if lead is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Lead not found"})
    if current_user.hierarchy_level == 1 and lead.assigned_to != current_user.id:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Access denied"})
    logs_result = await db.execute(
        select(CallLog).where(CallLog.lead_id == lead_id).order_by(CallLog.called_at.desc())
    )
    logs = logs_result.scalars().all()
    return {"items": [{"id": l.id, "called_at": l.called_at, "outcome": l.outcome, "duration_minutes": l.duration_minutes, "notes": l.notes} for l in logs]}


@router.get("/{lead_id}/score")
async def get_lead_score(
    lead_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(select(Lead).where(Lead.id == lead_id, Lead.is_deleted == 0))
    lead = result.scalar_one_or_none()
    if lead is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Lead not found"})
    score = await calculate_lead_score(db, lead)
    label = "Hot" if score >= 70 else "Warm" if score >= 40 else "Cold"
    return {"lead_id": lead_id, "score": score, "label": label}


@router.get("/{lead_id}/timeline")
async def get_lead_timeline(
    lead_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(
        select(ActivityLog).where(ActivityLog.entity_id == lead_id).order_by(ActivityLog.created_at.desc()).limit(50)
    )
    logs = result.scalars().all()
    return {
        "items": [
            {
                "id": l.id,
                "action": l.action,
                "user_id": l.user_id,
                "metadata": l.metadata_,
                "created_at": l.created_at,
            }
            for l in logs
        ]
    }
