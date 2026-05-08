from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.onboarding import OnboardingStep
from app.models.user import User
from app.api.deps import get_current_user

router = APIRouter(prefix="/onboarding", tags=["onboarding"])

STEPS = [
    {"key": "complete_profile", "label": "Complete your profile", "description": "Add your phone number and department"},
    {"key": "change_password", "label": "Change your password", "description": "Set a strong personal password"},
    {"key": "create_first_lead", "label": "Create your first lead", "description": "Add a new lead to the CRM"},
    {"key": "log_first_call", "label": "Log your first call", "description": "Record a call against a lead"},
    {"key": "set_follow_up", "label": "Schedule a follow-up", "description": "Set a follow-up date on a lead"},
    {"key": "send_message", "label": "Send a team message", "description": "Post in a channel"},
    {"key": "complete_task", "label": "Complete a task", "description": "Mark one of your tasks as done"},
]


async def _ensure_steps(db: AsyncSession, user_id: str) -> None:
    for step in STEPS:
        existing = (await db.execute(
            select(OnboardingStep).where(OnboardingStep.user_id == user_id, OnboardingStep.step_key == step["key"])
        )).scalar_one_or_none()
        if existing is None:
            db.add(OnboardingStep(user_id=user_id, step_key=step["key"]))
    await db.commit()


@router.get("")
async def get_onboarding(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    await _ensure_steps(db, current_user.id)
    result = await db.execute(select(OnboardingStep).where(OnboardingStep.user_id == current_user.id))
    db_steps = {s.step_key: s for s in result.scalars().all()}

    items = []
    completed_count = 0
    for step in STEPS:
        db_step = db_steps.get(step["key"])
        is_done = db_step.is_completed if db_step else 0
        if is_done:
            completed_count += 1
        items.append({
            "key": step["key"], "label": step["label"],
            "description": step["description"], "is_completed": is_done,
            "completed_at": db_step.completed_at if db_step else None,
        })

    return {
        "steps": items,
        "completed": completed_count,
        "total": len(STEPS),
        "progress_pct": round(completed_count / len(STEPS) * 100),
        "is_done": completed_count == len(STEPS),
    }


@router.post("/{step_key}/complete")
async def complete_step(
    step_key: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    await _ensure_steps(db, current_user.id)
    result = await db.execute(
        select(OnboardingStep).where(OnboardingStep.user_id == current_user.id, OnboardingStep.step_key == step_key)
    )
    step = result.scalar_one_or_none()
    if step and not step.is_completed:
        step.is_completed = 1
        step.completed_at = datetime.now(timezone.utc)
        await db.commit()
    return {"step_key": step_key, "completed": True}
