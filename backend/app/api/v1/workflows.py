from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.models.workflow import WorkflowRule, WorkflowLog
from app.models.user import User
from app.api.deps import require_level

router = APIRouter(prefix="/workflows", tags=["workflows"])

TRIGGER_ENTITIES = ["lead", "deal", "task", "call_log"]
TRIGGER_EVENTS = ["created", "status_changed", "overdue", "assigned", "follow_up_missed"]
ACTION_TYPES = ["create_task", "send_notification", "send_email", "send_sms", "assign_lead", "change_status", "create_escalation"]


class WorkflowCreate(BaseModel):
    name: str
    description: Optional[str] = None
    trigger_entity: str
    trigger_event: str
    conditions: list = []
    actions: list = []


class WorkflowUpdate(BaseModel):
    name: Optional[str] = None
    conditions: Optional[list] = None
    actions: Optional[list] = None
    is_active: Optional[int] = None


@router.get("")
async def list_workflows(current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    result = await db.execute(select(WorkflowRule).order_by(WorkflowRule.created_at.desc()))
    rules = result.scalars().all()
    return {"items": [{c.name: getattr(r, c.name) for c in r.__table__.columns} for r in rules], "total_count": len(rules)}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_workflow(body: WorkflowCreate, current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    rule = WorkflowRule(**body.model_dump(), created_by=current_user.id)
    db.add(rule)
    await db.commit()
    await db.refresh(rule)
    return {c.name: getattr(rule, c.name) for c in rule.__table__.columns}


@router.get("/{rule_id}")
async def get_workflow(rule_id: str, current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    rule = await db.get(WorkflowRule, rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Workflow not found"})
    return {c.name: getattr(rule, c.name) for c in rule.__table__.columns}


@router.put("/{rule_id}")
async def update_workflow(rule_id: str, body: WorkflowUpdate, current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    rule = await db.get(WorkflowRule, rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Workflow not found"})
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(rule, k, v)
    await db.commit()
    await db.refresh(rule)
    return {c.name: getattr(rule, c.name) for c in rule.__table__.columns}


@router.delete("/{rule_id}")
async def delete_workflow(rule_id: str, current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    rule = await db.get(WorkflowRule, rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Workflow not found"})
    await db.delete(rule)
    await db.commit()
    return {"message": "Deleted"}


@router.get("/{rule_id}/logs")
async def get_workflow_logs(rule_id: str, current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    result = await db.execute(select(WorkflowLog).where(WorkflowLog.rule_id == rule_id).order_by(WorkflowLog.executed_at.desc()).limit(50))
    logs = result.scalars().all()
    return {"items": [{c.name: getattr(l, c.name) for c in l.__table__.columns} for l in logs]}


@router.get("/meta/options")
async def get_workflow_options(current_user: User = Depends(require_level(2))) -> dict:
    return {"trigger_entities": TRIGGER_ENTITIES, "trigger_events": TRIGGER_EVENTS, "action_types": ACTION_TYPES}
