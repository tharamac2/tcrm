"""Bulk actions on leads."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from app.core.database import get_db
from app.models.lead import Lead
from app.models.user import User
from app.api.deps import get_current_user, require_level
from app.services.notification_service import write_activity

router = APIRouter(prefix="/bulk", tags=["bulk"])


class BulkAssign(BaseModel):
    lead_ids: list[str]
    user_id: str


class BulkStatus(BaseModel):
    lead_ids: list[str]
    status: str


class BulkDelete(BaseModel):
    lead_ids: list[str]


class BulkPriority(BaseModel):
    lead_ids: list[str]
    priority: str


@router.post("/leads/assign")
async def bulk_assign_leads(
    body: BulkAssign,
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(select(Lead).where(Lead.id.in_(body.lead_ids), Lead.is_deleted == 0))
    leads = result.scalars().all()
    for lead in leads:
        lead.assigned_to = body.user_id
    await write_activity(db, current_user.id, "lead.bulk_assign", "lead", "bulk", {"count": len(leads), "assigned_to": body.user_id})
    await db.commit()
    return {"updated": len(leads)}


@router.post("/leads/status")
async def bulk_update_status(
    body: BulkStatus,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(select(Lead).where(Lead.id.in_(body.lead_ids), Lead.is_deleted == 0))
    leads = result.scalars().all()
    for lead in leads:
        if current_user.hierarchy_level == 1 and lead.assigned_to != current_user.id:
            continue
        lead.status = body.status
    await write_activity(db, current_user.id, "lead.bulk_status", "lead", "bulk", {"count": len(leads), "status": body.status})
    await db.commit()
    return {"updated": len(leads)}


@router.post("/leads/priority")
async def bulk_update_priority(
    body: BulkPriority,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(select(Lead).where(Lead.id.in_(body.lead_ids), Lead.is_deleted == 0))
    leads = result.scalars().all()
    for lead in leads:
        lead.priority = body.priority
    await db.commit()
    return {"updated": len(leads)}


@router.post("/leads/delete")
async def bulk_delete_leads(
    body: BulkDelete,
    current_user: User = Depends(require_level(3)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(select(Lead).where(Lead.id.in_(body.lead_ids), Lead.is_deleted == 0))
    leads = result.scalars().all()
    for lead in leads:
        lead.is_deleted = 1
    await write_activity(db, current_user.id, "lead.bulk_delete", "lead", "bulk", {"count": len(leads)})
    await db.commit()
    return {"deleted": len(leads)}
