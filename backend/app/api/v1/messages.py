from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.core.database import get_db
from app.models.message import Message, Channel, ChannelMember
from app.models.user import User
from app.schemas.message import (
    MessageCreate, MessageOut, MessageListResponse,
    ChannelCreate, ChannelOut, ChannelListResponse, ChannelMemberAdd,
)
from app.api.deps import get_current_user, require_level

router = APIRouter(prefix="/messages", tags=["messages"])
channels_router = APIRouter(prefix="/channels", tags=["channels"])


@router.get("", response_model=MessageListResponse)
async def list_messages(
    channel_id: str = Query(None),
    recipient_id: str = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageListResponse:
    q = select(Message)
    if channel_id:
        q = q.where(Message.channel_id == channel_id)
    elif recipient_id:
        q = q.where(
            ((Message.sender_id == current_user.id) & (Message.recipient_id == recipient_id)) |
            ((Message.sender_id == recipient_id) & (Message.recipient_id == current_user.id))
        )
    else:
        q = q.where(
            (Message.recipient_id == current_user.id) | (Message.sender_id == current_user.id)
        )
    if current_user.hierarchy_level >= 2:
        pass
    else:
        q = q.where((Message.requires_approval == 0) | (Message.sender_id == current_user.id))
    total = (await db.execute(select(func.count()).select_from(q.subquery()))).scalar_one()
    result = await db.execute(q.order_by(Message.created_at.desc()).offset((page - 1) * limit).limit(limit))
    messages = result.scalars().all()
    items = []
    for m in messages:
        d = {col.name: getattr(m, col.name) for col in m.__table__.columns}
        sender = await db.get(User, m.sender_id)
        d["sender_name"] = sender.full_name if sender else None
        items.append(MessageOut(**d))
    return MessageListResponse(items=items, total_count=total, has_next=(page * limit) < total)


@router.post("", response_model=MessageOut, status_code=status.HTTP_201_CREATED)
async def send_message(
    body: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageOut:
    requires_approval = 0
    if body.recipient_id:
        recipient = await db.get(User, body.recipient_id)
        if recipient and (recipient.hierarchy_level - current_user.hierarchy_level) >= 2:
            requires_approval = 1
    msg = Message(
        sender_id=current_user.id,
        recipient_id=body.recipient_id,
        channel_id=body.channel_id,
        content=body.content,
        tag=body.tag,
        priority=body.priority,
        parent_message_id=body.parent_message_id,
        requires_approval=requires_approval,
    )
    db.add(msg)
    await db.commit()
    await db.refresh(msg)
    d = {col.name: getattr(msg, col.name) for col in msg.__table__.columns}
    d["sender_name"] = current_user.full_name
    return MessageOut(**d)


@router.get("/pending-approval", response_model=MessageListResponse)
async def pending_approval(
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> MessageListResponse:
    q = select(Message).where(Message.requires_approval == 1, Message.approved_by == None)
    total = (await db.execute(select(func.count()).select_from(q.subquery()))).scalar_one()
    result = await db.execute(q.order_by(Message.created_at.desc()))
    messages = result.scalars().all()
    items = []
    for m in messages:
        d = {col.name: getattr(m, col.name) for col in m.__table__.columns}
        d["sender_name"] = None
        items.append(MessageOut(**d))
    return MessageListResponse(items=items, total_count=total, has_next=False)


@router.post("/{message_id}/approve")
async def approve_message(
    message_id: str,
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    msg = await db.get(Message, message_id)
    if msg is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Message not found"})
    from datetime import datetime, timezone
    msg.approved_by = current_user.id
    msg.approved_at = datetime.now(timezone.utc)
    await db.commit()
    return {"message": "Message approved"}


@router.get("/{message_id}/thread")
async def get_thread(
    message_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(select(Message).where(Message.parent_message_id == message_id).order_by(Message.created_at.asc()))
    replies = result.scalars().all()
    items = []
    for m in replies:
        d = {col.name: getattr(m, col.name) for col in m.__table__.columns}
        d["sender_name"] = None
        items.append(MessageOut(**d))
    return {"items": items}


@channels_router.get("", response_model=ChannelListResponse)
async def list_channels(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ChannelListResponse:
    if current_user.hierarchy_level >= 3:
        q = select(Channel).where(Channel.is_active == 1)
    else:
        member_subq = select(ChannelMember.channel_id).where(ChannelMember.user_id == current_user.id)
        q = select(Channel).where(Channel.is_active == 1, Channel.id.in_(member_subq))
    total = (await db.execute(select(func.count()).select_from(q.subquery()))).scalar_one()
    result = await db.execute(q.offset((page - 1) * limit).limit(limit))
    channels = result.scalars().all()
    items = [ChannelOut(**{col.name: getattr(c, col.name) for col in c.__table__.columns}, unread_count=0) for c in channels]
    return ChannelListResponse(items=items, total_count=total, has_next=(page * limit) < total)


@channels_router.post("", response_model=ChannelOut, status_code=status.HTTP_201_CREATED)
async def create_channel(
    body: ChannelCreate,
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> ChannelOut:
    channel = Channel(**body.model_dump(), created_by=current_user.id)
    db.add(channel)
    await db.flush()
    member = ChannelMember(channel_id=channel.id, user_id=current_user.id)
    db.add(member)
    await db.commit()
    await db.refresh(channel)
    d = {col.name: getattr(channel, col.name) for col in channel.__table__.columns}
    d["unread_count"] = 0
    return ChannelOut(**d)


@channels_router.post("/{channel_id}/members")
async def add_members(
    channel_id: str,
    body: ChannelMemberAdd,
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    channel = await db.get(Channel, channel_id)
    if channel is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Channel not found"})
    for uid in body.user_ids:
        existing = await db.execute(select(ChannelMember).where(ChannelMember.channel_id == channel_id, ChannelMember.user_id == uid))
        if existing.scalar_one_or_none() is None:
            db.add(ChannelMember(channel_id=channel_id, user_id=uid))
    await db.commit()
    return {"message": "Members added"}


@channels_router.delete("/{channel_id}/members/{user_id}")
async def remove_member(
    channel_id: str,
    user_id: str,
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(select(ChannelMember).where(ChannelMember.channel_id == channel_id, ChannelMember.user_id == user_id))
    member = result.scalar_one_or_none()
    if member is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Member not found"})
    await db.delete(member)
    await db.commit()
    return {"message": "Member removed"}
