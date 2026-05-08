from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class CallLogCreate(BaseModel):
    lead_id: str
    called_at: datetime
    duration_minutes: int = 0
    direction: str = "outbound"
    outcome: str
    notes: Optional[str] = None
    next_action: Optional[str] = None
    follow_up_at: Optional[datetime] = None


class CallLogUpdate(BaseModel):
    duration_minutes: Optional[int] = None
    outcome: Optional[str] = None
    notes: Optional[str] = None
    next_action: Optional[str] = None
    follow_up_at: Optional[datetime] = None


class CallLogOut(BaseModel):
    id: str
    lead_id: str
    telecaller_id: str
    called_at: datetime
    duration_minutes: int
    direction: str
    outcome: str
    notes: Optional[str] = None
    next_action: Optional[str] = None
    follow_up_at: Optional[datetime] = None
    created_at: datetime
    telecaller_name: Optional[str] = None
    lead_contact_name: Optional[str] = None

    model_config = {"from_attributes": True}


class CallLogListResponse(BaseModel):
    items: list[CallLogOut]
    total_count: int
    has_next: bool


class CallLogStatsResponse(BaseModel):
    today: int = 0
    this_week: int = 0
    this_month: int = 0
    outcomes: dict = {}
