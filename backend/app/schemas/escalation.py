from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class EscalationCreate(BaseModel):
    type: str = "manual"
    source_entity: str
    source_id: str
    notes: Optional[str] = None


class EscalationAcknowledge(BaseModel):
    notes: Optional[str] = None


class EscalationResolve(BaseModel):
    notes: Optional[str] = None


class EscalationOut(BaseModel):
    id: str
    type: str
    source_entity: str
    source_id: str
    current_level: int
    escalated_to: Optional[str] = None
    escalated_from: Optional[str] = None
    status: str
    resolved_at: Optional[datetime] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    escalated_to_name: Optional[str] = None

    model_config = {"from_attributes": True}


class EscalationListResponse(BaseModel):
    items: list[EscalationOut]
    total_count: int
    has_next: bool


class EscalationStatsOut(BaseModel):
    open: int
    acknowledged: int
    resolved: int
    total: int
    by_type: dict
