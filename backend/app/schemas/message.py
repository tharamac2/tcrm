from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class ChannelCreate(BaseModel):
    name: str
    description: Optional[str] = None
    type: str
    min_level_to_post: int = 1


class ChannelOut(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    type: str
    created_by: str
    min_level_to_post: int
    is_active: int
    created_at: datetime
    unread_count: Optional[int] = None

    model_config = {"from_attributes": True}


class ChannelListResponse(BaseModel):
    items: list[ChannelOut]
    total_count: int
    has_next: bool


class ChannelMemberAdd(BaseModel):
    user_ids: list[str]


class MessageCreate(BaseModel):
    content: str
    channel_id: Optional[str] = None
    recipient_id: Optional[str] = None
    tag: str = "general"
    priority: str = "normal"
    parent_message_id: Optional[str] = None


class MessageOut(BaseModel):
    id: str
    sender_id: str
    recipient_id: Optional[str] = None
    channel_id: Optional[str] = None
    content: str
    tag: str
    priority: str
    status: str
    parent_message_id: Optional[str] = None
    requires_approval: int
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None
    created_at: datetime
    sender_name: Optional[str] = None

    model_config = {"from_attributes": True}


class MessageListResponse(BaseModel):
    items: list[MessageOut]
    total_count: int
    has_next: bool
