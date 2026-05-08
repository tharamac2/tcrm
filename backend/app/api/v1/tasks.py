from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.core.database import get_db
from app.models.task import Task
from app.models.user import User
from app.schemas.task import TaskCreate, TaskUpdate, TaskStatusUpdate, TaskOut, TaskListResponse
from app.api.deps import get_current_user, require_level
from app.services.notification_service import write_activity

router = APIRouter(prefix="/tasks", tags=["tasks"])


def _build_task_out(task: Task, assignee_name: str | None, assigner_name: str | None) -> TaskOut:
    d = {col.name: getattr(task, col.name) for col in task.__table__.columns}
    d["assignee_name"] = assignee_name
    d["assigner_name"] = assigner_name
    return TaskOut(**d)


@router.get("", response_model=TaskListResponse)
async def list_tasks(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    status: str = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TaskListResponse:
    q = select(Task).where(Task.is_deleted == 0)
    if current_user.hierarchy_level == 1:
        q = q.where(Task.assigned_to == current_user.id)
    if status:
        q = q.where(Task.status == status)
    total = (await db.execute(select(func.count()).select_from(q.subquery()))).scalar_one()
    result = await db.execute(q.order_by(Task.due_date.asc()).offset((page - 1) * limit).limit(limit))
    tasks = result.scalars().all()
    items = []
    for t in tasks:
        assignee = await db.get(User, t.assigned_to)
        assigner = await db.get(User, t.assigned_by)
        items.append(_build_task_out(t, assignee.full_name if assignee else None, assigner.full_name if assigner else None))
    return TaskListResponse(items=items, total_count=total, has_next=(page * limit) < total)


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
async def create_task(
    body: TaskCreate,
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> TaskOut:
    task = Task(**body.model_dump(), assigned_by=current_user.id)
    db.add(task)
    await db.flush()
    await write_activity(db, current_user.id, "task.create", "task", task.id, {"title": task.title})
    await db.commit()
    await db.refresh(task)
    return _build_task_out(task, None, current_user.full_name)


@router.get("/today", response_model=TaskListResponse)
async def get_today_tasks(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TaskListResponse:
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start.replace(hour=23, minute=59, second=59)
    q = select(Task).where(
        Task.is_deleted == 0,
        Task.assigned_to == current_user.id,
        Task.due_date >= today_start,
        Task.due_date <= today_end,
    )
    result = await db.execute(q)
    tasks = result.scalars().all()
    items = []
    for t in tasks:
        items.append(_build_task_out(t, None, None))
    return TaskListResponse(items=items, total_count=len(items), has_next=False)


@router.get("/overdue", response_model=TaskListResponse)
async def get_overdue_tasks(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> TaskListResponse:
    now = datetime.now(timezone.utc)
    q = select(Task).where(Task.is_deleted == 0, Task.due_date < now, Task.status.in_(["pending", "in_progress"]))
    total = (await db.execute(select(func.count()).select_from(q.subquery()))).scalar_one()
    result = await db.execute(q.order_by(Task.due_date.asc()).offset((page - 1) * limit).limit(limit))
    tasks = result.scalars().all()
    items = [_build_task_out(t, None, None) for t in tasks]
    return TaskListResponse(items=items, total_count=total, has_next=(page * limit) < total)


@router.get("/{task_id}", response_model=TaskOut)
async def get_task(
    task_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TaskOut:
    task = await db.get(Task, task_id)
    if task is None or task.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Task not found"})
    if current_user.hierarchy_level == 1 and task.assigned_to != current_user.id:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Access denied"})
    return _build_task_out(task, None, None)


@router.put("/{task_id}", response_model=TaskOut)
async def update_task(
    task_id: str,
    body: TaskUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TaskOut:
    task = await db.get(Task, task_id)
    if task is None or task.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Task not found"})
    if current_user.hierarchy_level == 1 and task.assigned_to != current_user.id:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Access denied"})
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    await write_activity(db, current_user.id, "task.update", "task", task.id, {})
    await db.commit()
    await db.refresh(task)
    return _build_task_out(task, None, None)


@router.patch("/{task_id}/status")
async def update_task_status(
    task_id: str,
    body: TaskStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    task = await db.get(Task, task_id)
    if task is None or task.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Task not found"})
    if current_user.hierarchy_level == 1 and task.assigned_to != current_user.id:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Access denied"})
    task.status = body.status
    await write_activity(db, current_user.id, "task.status_change", "task", task.id, {"status": body.status})
    await db.commit()
    return {"message": "Status updated"}
