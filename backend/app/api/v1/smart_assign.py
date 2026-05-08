"""Smart lead assignment based on telecaller workload and performance score."""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from app.core.database import get_db
from app.models.lead import Lead
from app.models.call_log import CallLog
from app.models.user import User
from app.models.role import Role
from app.api.deps import require_level

router = APIRouter(prefix="/smart-assign", tags=["smart-assign"])


async def _score_telecaller(db: AsyncSession, user: User) -> float:
    assigned = (await db.execute(select(func.count(Lead.id)).where(Lead.assigned_to == user.id, Lead.is_deleted == 0))).scalar_one()
    converted = (await db.execute(select(func.count(Lead.id)).where(Lead.assigned_to == user.id, Lead.is_deleted == 0, Lead.status == "converted"))).scalar_one()
    calls_week = (await db.execute(select(func.count(CallLog.id)).where(CallLog.telecaller_id == user.id))).scalar_one()
    workload_score = max(0, 100 - assigned * 2)
    conv_score = (converted / assigned * 100) if assigned > 0 else 0
    activity_score = min(calls_week, 50)
    return workload_score * 0.4 + conv_score * 0.4 + activity_score * 0.2


@router.get("/recommendation")
async def get_assignment_recommendation(
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    tele_role = (await db.execute(select(Role).where(Role.name == "Telecaller"))).scalar_one_or_none()
    if not tele_role:
        return {"recommendations": []}
    telecallers_result = await db.execute(select(User).where(User.role_id == tele_role.id, User.status == "active", User.is_deleted == 0))
    telecallers = telecallers_result.scalars().all()
    scored = []
    for tc in telecallers:
        score = await _score_telecaller(db, tc)
        assigned_count = (await db.execute(select(func.count(Lead.id)).where(Lead.assigned_to == tc.id, Lead.is_deleted == 0))).scalar_one()
        scored.append({"user_id": tc.id, "name": tc.full_name, "score": round(score, 1), "current_load": assigned_count})
    scored.sort(key=lambda x: x["score"], reverse=True)
    return {"recommendations": scored[:5], "best_choice": scored[0] if scored else None}


class SmartAssignBulk(BaseModel):
    lead_ids: list[str]


@router.post("/bulk")
async def smart_assign_leads(
    body: SmartAssignBulk,
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    rec = await get_assignment_recommendation(current_user, db)
    best = rec.get("best_choice")
    if not best:
        return {"assigned": 0, "message": "No telecallers available"}
    leads_result = await db.execute(select(Lead).where(Lead.id.in_(body.lead_ids), Lead.is_deleted == 0))
    leads = leads_result.scalars().all()
    for lead in leads:
        lead.assigned_to = best["user_id"]
    await db.commit()
    return {"assigned": len(leads), "assigned_to": best["name"], "user_id": best["user_id"]}
