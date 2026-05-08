from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel


class LeadBase(BaseModel):
    contact_name: str
    company_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    whatsapp: Optional[str] = None
    source: str
    campaign_id: Optional[str] = None
    status: str = "new"
    priority: str = "medium"
    notes: Optional[str] = None
    address: Optional[str] = None
    next_follow_up: Optional[datetime] = None


class LeadCreate(LeadBase):
    assigned_to: Optional[str] = None


class LeadUpdate(BaseModel):
    contact_name: Optional[str] = None
    company_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    whatsapp: Optional[str] = None
    source: Optional[str] = None
    campaign_id: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    notes: Optional[str] = None
    address: Optional[str] = None
    next_follow_up: Optional[datetime] = None
    assigned_to: Optional[str] = None


class LeadStatusUpdate(BaseModel):
    status: str


class LeadAssign(BaseModel):
    user_id: str


class LeadFollowUp(BaseModel):
    follow_up_at: datetime


class LeadOut(LeadBase):
    id: str
    assigned_to: Optional[str] = None
    created_by: Optional[str] = None
    last_contacted: Optional[datetime] = None
    metadata_: Optional[dict] = None
    is_deleted: int
    created_at: datetime
    updated_at: datetime
    assignee_name: Optional[str] = None
    campaign_name: Optional[str] = None

    model_config = {"from_attributes": True}


class LeadListResponse(BaseModel):
    items: list[LeadOut]
    total_count: int
    has_next: bool


class LeadStatsResponse(BaseModel):
    new: int = 0
    contacted: int = 0
    interested: int = 0
    not_interested: int = 0
    converted: int = 0
    lost: int = 0
    total: int = 0
