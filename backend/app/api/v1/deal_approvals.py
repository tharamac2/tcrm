from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from decimal import Decimal
from typing import Optional
from app.core.database import get_db
from app.models.deal_approval import DealApproval
from app.models.deal import Deal
from app.models.notification import Notification
from app.models.user import User
from app.api.deps import get_current_user, require_level

router = APIRouter(prefix="/deal-approvals", tags=["deal-approvals"])

APPROVAL_THRESHOLD = Decimal("100000")


class ApprovalRequest(BaseModel):
    deal_id: str
    reason: Optional[str] = None


class ApprovalDecision(BaseModel):
    status: str  # approved / rejected
    note: Optional[str] = None


@router.get("")
async def list_approvals(current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    q = select(DealApproval)
    if current_user.hierarchy_level == 2:
        q = q.where(DealApproval.approver_id == current_user.id)
    result = await db.execute(q.order_by(DealApproval.created_at.desc()).limit(100))
    approvals = result.scalars().all()
    items = []
    for a in approvals:
        d = {c.name: getattr(a, c.name) for c in a.__table__.columns}
        deal = await db.get(Deal, a.deal_id)
        d["deal_title"] = deal.title if deal else "Unknown"
        d["deal_value"] = float(deal.value) if deal else 0
        items.append(d)
    return {"items": items, "total_count": len(items)}


@router.post("", status_code=status.HTTP_201_CREATED)
async def request_approval(body: ApprovalRequest, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    deal = await db.get(Deal, body.deal_id)
    if not deal or deal.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Deal not found"})
    approver_id = current_user.manager_id
    approval = DealApproval(deal_id=body.deal_id, requested_by=current_user.id, approver_id=approver_id, threshold_value=deal.value, reason=body.reason)
    db.add(approval)
    if approver_id:
        notif = Notification(user_id=approver_id, title="Deal Approval Required", body=f"Deal '{deal.title}' worth ₹{float(deal.value):,.0f} requires your approval.", type="system", link_entity_type="deal", link_entity_id=deal.id)
        db.add(notif)
    await db.commit()
    await db.refresh(approval)
    return {c.name: getattr(approval, c.name) for c in approval.__table__.columns}


@router.post("/{approval_id}/decide")
async def decide_approval(approval_id: str, body: ApprovalDecision, current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    approval = await db.get(DealApproval, approval_id)
    if not approval:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Approval not found"})
    approval.status = body.status
    approval.approver_id = current_user.id
    approval.approver_note = body.note
    approval.decided_at = datetime.now(timezone.utc)
    notif = Notification(user_id=approval.requested_by, title=f"Deal Approval {body.status.capitalize()}", body=f"Your deal approval request has been {body.status}. {body.note or ''}", type="system", link_entity_type="deal", link_entity_id=approval.deal_id)
    db.add(notif)
    await db.commit()
    return {"message": f"Deal approval {body.status}"}
