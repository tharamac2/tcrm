import hmac, hashlib, json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
import httpx
from app.core.database import get_db
from app.models.webhook import Webhook
from app.models.user import User
from app.api.deps import require_level

router = APIRouter(prefix="/webhooks", tags=["webhooks"])

WEBHOOK_EVENTS = [
    "lead.created", "lead.status_changed", "lead.assigned",
    "deal.created", "deal.stage_changed", "deal.payment_updated",
    "task.created", "task.completed", "task.overdue",
    "escalation.created", "escalation.resolved",
    "call_log.created",
]


class WebhookCreate(BaseModel):
    name: str
    url: str
    secret: Optional[str] = None
    events: list[str]


class WebhookUpdate(BaseModel):
    name: Optional[str] = None
    url: Optional[str] = None
    events: Optional[list[str]] = None
    is_active: Optional[int] = None


@router.get("")
async def list_webhooks(current_user: User = Depends(require_level(3)), db: AsyncSession = Depends(get_db)) -> dict:
    result = await db.execute(select(Webhook).order_by(Webhook.created_at.desc()))
    hooks = result.scalars().all()
    return {"items": [{c.name: getattr(h, c.name) for c in h.__table__.columns} for h in hooks]}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_webhook(body: WebhookCreate, current_user: User = Depends(require_level(3)), db: AsyncSession = Depends(get_db)) -> dict:
    hook = Webhook(**body.model_dump(), created_by=current_user.id)
    db.add(hook)
    await db.commit()
    await db.refresh(hook)
    return {c.name: getattr(hook, c.name) for c in hook.__table__.columns}


@router.put("/{hook_id}")
async def update_webhook(hook_id: str, body: WebhookUpdate, current_user: User = Depends(require_level(3)), db: AsyncSession = Depends(get_db)) -> dict:
    hook = await db.get(Webhook, hook_id)
    if not hook:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Webhook not found"})
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(hook, k, v)
    await db.commit()
    return {c.name: getattr(hook, c.name) for c in hook.__table__.columns}


@router.delete("/{hook_id}")
async def delete_webhook(hook_id: str, current_user: User = Depends(require_level(3)), db: AsyncSession = Depends(get_db)) -> dict:
    hook = await db.get(Webhook, hook_id)
    if not hook:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Webhook not found"})
    await db.delete(hook)
    await db.commit()
    return {"message": "Deleted"}


@router.post("/{hook_id}/test")
async def test_webhook(hook_id: str, current_user: User = Depends(require_level(3)), db: AsyncSession = Depends(get_db)) -> dict:
    hook = await db.get(Webhook, hook_id)
    if not hook:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Webhook not found"})
    payload = {"event": "webhook.test", "timestamp": datetime.now(timezone.utc).isoformat(), "data": {"message": "Test from Tharamac CRM"}}
    headers = {"Content-Type": "application/json", "X-TCRM-Event": "webhook.test"}
    if hook.secret:
        sig = hmac.new(hook.secret.encode(), json.dumps(payload).encode(), hashlib.sha256).hexdigest()
        headers["X-TCRM-Signature"] = f"sha256={sig}"
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.post(str(hook.url), json=payload, headers=headers)
        hook.success_count = (hook.success_count or 0) + 1
        hook.last_triggered_at = datetime.now(timezone.utc)
        await db.commit()
        return {"success": True, "status_code": r.status_code, "response": r.text[:200]}
    except Exception as e:
        hook.failure_count = (hook.failure_count or 0) + 1
        await db.commit()
        return {"success": False, "error": str(e)}


@router.get("/events/list")
async def list_events(current_user: User = Depends(require_level(3))) -> dict:
    return {"events": WEBHOOK_EVENTS}


async def trigger_webhook(db: AsyncSession, event: str, data: dict) -> None:
    """Called after CRM actions to dispatch webhook events."""
    result = await db.execute(select(Webhook).where(Webhook.is_active == 1))
    hooks = result.scalars().all()
    payload = {"event": event, "timestamp": datetime.now(timezone.utc).isoformat(), "data": data}
    for hook in hooks:
        if event not in (hook.events or []):
            continue
        headers = {"Content-Type": "application/json", "X-TCRM-Event": event}
        if hook.secret:
            sig = hmac.new(hook.secret.encode(), json.dumps(payload).encode(), hashlib.sha256).hexdigest()
            headers["X-TCRM-Signature"] = f"sha256={sig}"
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                await client.post(str(hook.url), json=payload, headers=headers)
            hook.success_count = (hook.success_count or 0) + 1
            hook.last_triggered_at = datetime.now(timezone.utc)
        except Exception:
            hook.failure_count = (hook.failure_count or 0) + 1
