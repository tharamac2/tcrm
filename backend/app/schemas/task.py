from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class TaskBase(BaseModel):
    title: str
    description: Optional[str] = None
    category: str = "general"
    assigned_to: str
    due_date: datetime
    priority: str = "medium"
    related_lead_id: Optional[str] = None
    related_deal_id: Optional[str] = None


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    assigned_to: Optional[str] = None
    due_date: Optional[datetime] = None
    priority: Optional[str] = None
    related_lead_id: Optional[str] = None
    related_deal_id: Optional[str] = None


class TaskStatusUpdate(BaseModel):
    status: str


class TaskOut(TaskBase):
    id: str
    assigned_by: str
    status: str
    is_deleted: int
    created_at: datetime
    updated_at: datetime
    assignee_name: Optional[str] = None
    assigner_name: Optional[str] = None

    model_config = {"from_attributes": True}


class TaskListResponse(BaseModel):
    items: list[TaskOut]
    total_count: int
    has_next: bool
