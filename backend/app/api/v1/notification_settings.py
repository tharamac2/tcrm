from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.models.notification_settings import NotificationSettings
from app.models.user import User
from app.api.deps import get_current_user

router = APIRouter(prefix="/notification-settings", tags=["notification-settings"])


class SettingsUpdate(BaseModel):
    telegram_chat_id: Optional[str] = None
    telegram_enabled: Optional[int] = None
    slack_webhook_url: Optional[str] = None
    slack_enabled: Optional[int] = None
    email_enabled: Optional[int] = None
    lead_assigned: Optional[int] = None
    task_due: Optional[int] = None
    payment_overdue: Optional[int] = None
    escalation_raised: Optional[int] = None


@router.get("")
async def get_notification_settings(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    settings = (await db.execute(select(NotificationSettings).where(NotificationSettings.user_id == current_user.id))).scalar_one_or_none()
    if not settings:
        settings = NotificationSettings(user_id=current_user.id)
        db.add(settings)
        await db.commit()
        await db.refresh(settings)
    return {c.name: getattr(settings, c.name) for c in settings.__table__.columns}


@router.put("")
async def update_notification_settings(body: SettingsUpdate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    settings = (await db.execute(select(NotificationSettings).where(NotificationSettings.user_id == current_user.id))).scalar_one_or_none()
    if not settings:
        settings = NotificationSettings(user_id=current_user.id)
        db.add(settings)
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(settings, k, v)
    await db.commit()
    await db.refresh(settings)
    return {c.name: getattr(settings, c.name) for c in settings.__table__.columns}


@router.post("/test-telegram")
async def test_telegram(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    settings = (await db.execute(select(NotificationSettings).where(NotificationSettings.user_id == current_user.id))).scalar_one_or_none()
    if not settings or not settings.telegram_chat_id:
        return {"success": False, "message": "No Telegram chat ID configured"}
    from app.services.notification_dispatch import send_telegram_notification
    ok = await send_telegram_notification(settings.telegram_chat_id, f"Hello {current_user.full_name}! Your Tharamac CRM Telegram notifications are working.")
    return {"success": ok}


@router.post("/test-slack")
async def test_slack(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    settings = (await db.execute(select(NotificationSettings).where(NotificationSettings.user_id == current_user.id))).scalar_one_or_none()
    if not settings or not settings.slack_webhook_url:
        return {"success": False, "message": "No Slack webhook URL configured"}
    from app.services.notification_dispatch import send_slack_notification
    ok = await send_slack_notification(settings.slack_webhook_url, f"Hello {current_user.full_name}! Your Tharamac CRM Slack notifications are working.")
    return {"success": ok}
