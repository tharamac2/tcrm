from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.core.database import get_db
from app.models.campaign import Campaign
from app.models.lead import Lead
from app.models.user import User
from app.schemas.campaign import (
    CampaignCreate, CampaignUpdate, CampaignStatusUpdate,
    CampaignOut, CampaignListResponse, CampaignStatsOut,
)
from app.api.deps import get_current_user, require_level
from app.services.notification_service import write_activity

router = APIRouter(prefix="/campaigns", tags=["campaigns"])


def _can_access_campaign(current_user: User) -> bool:
    from app.models.role import Role
    return current_user.hierarchy_level >= 2


@router.get("", response_model=CampaignListResponse)
async def list_campaigns(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CampaignListResponse:
    q = select(Campaign).where(Campaign.is_deleted == 0)
    count_result = await db.execute(select(func.count()).select_from(q.subquery()))
    total = count_result.scalar_one()
    result = await db.execute(q.order_by(Campaign.created_at.desc()).offset((page - 1) * limit).limit(limit))
    campaigns = result.scalars().all()
    items = []
    for c in campaigns:
        d = {col.name: getattr(c, col.name) for col in c.__table__.columns}
        leads_count = (await db.execute(select(func.count(Lead.id)).where(Lead.campaign_id == c.id, Lead.is_deleted == 0))).scalar_one()
        d["lead_count"] = leads_count
        items.append(CampaignOut(**d))
    return CampaignListResponse(items=items, total_count=total, has_next=(page * limit) < total)


@router.post("", response_model=CampaignOut, status_code=status.HTTP_201_CREATED)
async def create_campaign(
    body: CampaignCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CampaignOut:
    campaign = Campaign(**body.model_dump(), created_by=current_user.id)
    db.add(campaign)
    await db.flush()
    await write_activity(db, current_user.id, "campaign.create", "campaign", campaign.id, {"name": campaign.name})
    await db.commit()
    await db.refresh(campaign)
    d = {col.name: getattr(campaign, col.name) for col in campaign.__table__.columns}
    d["lead_count"] = 0
    return CampaignOut(**d)


@router.get("/{campaign_id}", response_model=CampaignOut)
async def get_campaign(
    campaign_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CampaignOut:
    campaign = await db.get(Campaign, campaign_id)
    if campaign is None or campaign.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Campaign not found"})
    d = {col.name: getattr(campaign, col.name) for col in campaign.__table__.columns}
    leads_count = (await db.execute(select(func.count(Lead.id)).where(Lead.campaign_id == campaign_id, Lead.is_deleted == 0))).scalar_one()
    d["lead_count"] = leads_count
    return CampaignOut(**d)


@router.put("/{campaign_id}", response_model=CampaignOut)
async def update_campaign(
    campaign_id: str,
    body: CampaignUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CampaignOut:
    campaign = await db.get(Campaign, campaign_id)
    if campaign is None or campaign.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Campaign not found"})
    if current_user.hierarchy_level == 1 and campaign.created_by != current_user.id:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Access denied"})
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(campaign, field, value)
    await db.commit()
    await db.refresh(campaign)
    d = {col.name: getattr(campaign, col.name) for col in campaign.__table__.columns}
    d["lead_count"] = 0
    return CampaignOut(**d)


@router.patch("/{campaign_id}/status")
async def update_campaign_status(
    campaign_id: str,
    body: CampaignStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    campaign = await db.get(Campaign, campaign_id)
    if campaign is None or campaign.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Campaign not found"})
    if current_user.hierarchy_level == 1 and campaign.created_by != current_user.id:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Access denied"})
    campaign.status = body.status
    await db.commit()
    return {"message": "Status updated"}


@router.get("/{campaign_id}/leads")
async def get_campaign_leads(
    campaign_id: str,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    q = select(Lead).where(Lead.campaign_id == campaign_id, Lead.is_deleted == 0)
    total = (await db.execute(select(func.count()).select_from(q.subquery()))).scalar_one()
    result = await db.execute(q.offset((page - 1) * limit).limit(limit))
    leads = result.scalars().all()
    return {
        "items": [{"id": l.id, "contact_name": l.contact_name, "status": l.status, "created_at": l.created_at} for l in leads],
        "total_count": total,
        "has_next": (page * limit) < total,
    }


@router.get("/{campaign_id}/stats", response_model=CampaignStatsOut)
async def get_campaign_stats(
    campaign_id: str,
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> CampaignStatsOut:
    campaign = await db.get(Campaign, campaign_id)
    if campaign is None or campaign.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Campaign not found"})
    total_leads = (await db.execute(select(func.count(Lead.id)).where(Lead.campaign_id == campaign_id, Lead.is_deleted == 0))).scalar_one()
    converted = (await db.execute(select(func.count(Lead.id)).where(Lead.campaign_id == campaign_id, Lead.is_deleted == 0, Lead.status == "converted"))).scalar_one()
    conv_rate = (converted / total_leads * 100) if total_leads > 0 else 0.0
    roi = None
    if campaign.budget and campaign.budget > 0 and converted > 0:
        roi = float(converted * 1000 - float(campaign.spent)) / float(campaign.budget) * 100
    return CampaignStatsOut(
        total_leads=total_leads,
        converted_leads=converted,
        conversion_rate=conv_rate,
        budget=campaign.budget,
        spent=campaign.spent,
        roi_estimate=roi,
    )
