from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from decimal import Decimal
from typing import Optional
from datetime import date
from app.core.database import get_db
from app.models.proposal import Proposal
from app.models.user import User
from app.api.deps import get_current_user, require_level
from app.core.config import settings

router = APIRouter(prefix="/proposals", tags=["proposals"])


class ProposalCreate(BaseModel):
    title: str
    client_name: str
    client_company: Optional[str] = None
    lead_id: Optional[str] = None
    deal_id: Optional[str] = None
    executive_summary: Optional[str] = None
    scope_of_work: Optional[str] = None
    deliverables: list = []
    timeline: Optional[str] = None
    pricing: list = []
    total_value: Decimal = Decimal("0")
    currency: str = "INR"
    valid_until: Optional[date] = None
    terms: Optional[str] = None


class ProposalUpdate(BaseModel):
    title: Optional[str] = None
    executive_summary: Optional[str] = None
    scope_of_work: Optional[str] = None
    deliverables: Optional[list] = None
    timeline: Optional[str] = None
    pricing: Optional[list] = None
    total_value: Optional[Decimal] = None
    valid_until: Optional[date] = None
    terms: Optional[str] = None
    status: Optional[str] = None


async def _next_proposal_number(db: AsyncSession) -> str:
    count = (await db.execute(select(func.count(Proposal.id)))).scalar_one()
    return f"PROP-{(count + 1):04d}"


@router.get("")
async def list_proposals(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    q = select(Proposal).where(Proposal.is_deleted == 0)
    if current_user.hierarchy_level == 1:
        q = q.where(Proposal.created_by == current_user.id)
    result = await db.execute(q.order_by(Proposal.created_at.desc()).limit(100))
    proposals = result.scalars().all()
    return {"items": [{c.name: getattr(p, c.name) for c in p.__table__.columns} for p in proposals], "total_count": len(proposals)}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_proposal(body: ProposalCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    proposal = Proposal(**body.model_dump(), proposal_number=await _next_proposal_number(db), created_by=current_user.id)
    db.add(proposal)
    await db.commit()
    await db.refresh(proposal)
    return {c.name: getattr(proposal, c.name) for c in proposal.__table__.columns}


@router.get("/{proposal_id}")
async def get_proposal(proposal_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    p = await db.get(Proposal, proposal_id)
    if not p or p.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Proposal not found"})
    return {c.name: getattr(p, c.name) for c in p.__table__.columns}


@router.put("/{proposal_id}")
async def update_proposal(proposal_id: str, body: ProposalUpdate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    p = await db.get(Proposal, proposal_id)
    if not p or p.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Proposal not found"})
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(p, k, v)
    await db.commit()
    await db.refresh(p)
    return {c.name: getattr(p, c.name) for c in p.__table__.columns}


@router.delete("/{proposal_id}")
async def delete_proposal(proposal_id: str, current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    p = await db.get(Proposal, proposal_id)
    if not p or p.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Proposal not found"})
    p.is_deleted = 1
    await db.commit()
    return {"message": "Deleted"}


@router.get("/{proposal_id}/pdf")
async def download_proposal_pdf(proposal_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> Response:
    p = await db.get(Proposal, proposal_id)
    if not p or p.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Proposal not found"})
    from app.services.pdf_service import generate_report_pdf
    headers_list = ["Item", "Amount (INR)"]
    rows = [[item.get("item", ""), f"₹{float(item.get('amount', 0)):,.2f}"] for item in (p.pricing or [])]
    rows.append(["TOTAL", f"₹{float(p.total_value):,.2f}"])
    pdf = generate_report_pdf(f"Proposal: {p.title}", headers_list, rows, settings.COMPANY_NAME)
    filename = f"{p.proposal_number}.pdf"
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename={filename}"})
