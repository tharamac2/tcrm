from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from app.core.database import get_db
from app.models.system_settings import SystemSettings
from app.models.user import User
from app.api.deps import require_level

router = APIRouter(prefix="/settings", tags=["settings"])

DEFAULT_SETTINGS = [
    {"key": "company_name", "value": "Tharamac", "label": "Company Name", "group": "general"},
    {"key": "company_logo_url", "value": "", "label": "Company Logo URL", "group": "general"},
    {"key": "default_currency", "value": "INR", "label": "Default Currency", "group": "finance"},
    {"key": "timezone", "value": "Asia/Kolkata", "label": "Timezone", "group": "general"},
    {"key": "escalation_sla_hours", "value": "4", "label": "Escalation SLA (hours)", "group": "operations"},
    {"key": "lead_score_threshold_hot", "value": "70", "label": "Hot Lead Score Threshold", "group": "leads"},
    {"key": "lead_score_threshold_warm", "value": "40", "label": "Warm Lead Score Threshold", "group": "leads"},
    {"key": "invoice_prefix", "value": "INV", "label": "Invoice Number Prefix", "group": "finance"},
    {"key": "quote_prefix", "value": "QUO", "label": "Quotation Number Prefix", "group": "finance"},
    {"key": "smtp_from_name", "value": "Tharamac CRM", "label": "Email From Name", "group": "email"},
    {"key": "working_hours_start", "value": "09:00", "label": "Working Hours Start", "group": "general"},
    {"key": "working_hours_end", "value": "18:00", "label": "Working Hours End", "group": "general"},
]


class SettingUpdate(BaseModel):
    value: str


class BulkSettingsUpdate(BaseModel):
    settings: dict[str, str]


async def _ensure_defaults(db: AsyncSession) -> None:
    for s in DEFAULT_SETTINGS:
        existing = (await db.execute(select(SystemSettings).where(SystemSettings.key == s["key"]))).scalar_one_or_none()
        if existing is None:
            db.add(SystemSettings(**s))
    await db.commit()


@router.get("")
async def get_settings(
    current_user: User = Depends(require_level(3)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    await _ensure_defaults(db)
    result = await db.execute(select(SystemSettings).order_by(SystemSettings.group, SystemSettings.key))
    settings = result.scalars().all()
    return {
        "settings": [
            {"key": s.key, "value": s.value, "label": s.label, "group": s.group, "updated_at": s.updated_at}
            for s in settings
        ]
    }


@router.put("/{key}")
async def update_setting(
    key: str,
    body: SettingUpdate,
    current_user: User = Depends(require_level(4)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    setting = (await db.execute(select(SystemSettings).where(SystemSettings.key == key))).scalar_one_or_none()
    if not setting:
        db.add(SystemSettings(key=key, value=body.value, label=key.replace("_", " ").title(), group="custom"))
    else:
        setting.value = body.value
    await db.commit()
    return {"key": key, "value": body.value}


@router.put("")
async def bulk_update_settings(
    body: BulkSettingsUpdate,
    current_user: User = Depends(require_level(4)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    for key, value in body.settings.items():
        setting = (await db.execute(select(SystemSettings).where(SystemSettings.key == key))).scalar_one_or_none()
        if setting:
            setting.value = value
    await db.commit()
    return {"updated": len(body.settings)}
