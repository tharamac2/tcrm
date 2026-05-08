from datetime import date, datetime
from typing import Optional
from decimal import Decimal
from pydantic import BaseModel


class CampaignBase(BaseModel):
    name: str
    description: Optional[str] = None
    channel: str
    budget: Optional[Decimal] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    target_leads: Optional[int] = None


class CampaignCreate(CampaignBase):
    pass


class CampaignUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    channel: Optional[str] = None
    budget: Optional[Decimal] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    target_leads: Optional[int] = None


class CampaignStatusUpdate(BaseModel):
    status: str


class CampaignOut(CampaignBase):
    id: str
    spent: Decimal
    status: str
    created_by: str
    is_deleted: int
    created_at: datetime
    updated_at: datetime
    lead_count: Optional[int] = None

    model_config = {"from_attributes": True}


class CampaignListResponse(BaseModel):
    items: list[CampaignOut]
    total_count: int
    has_next: bool


class CampaignStatsOut(BaseModel):
    total_leads: int
    converted_leads: int
    conversion_rate: float
    budget: Optional[Decimal]
    spent: Decimal
    roi_estimate: Optional[float]
