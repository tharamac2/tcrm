from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.models.task_comment import TaskComment
from app.models.task import Task
from app.models.user import User
from app.models.notification import Notification
from app.api.deps import get_current_user

router = APIRouter(prefix="/task-comments", tags=["task-comments"])


class CommentCreate(BaseModel):
    content: str
    mentions: Optional[list[str]] = None  # list of user_ids


@router.get("/{task_id}")
async def list_comments(task_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    result = await db.execute(select(TaskComment).where(TaskComment.task_id == task_id, TaskComment.is_deleted == 0).order_by(TaskComment.created_at.asc()))
    comments = result.scalars().all()
    items = []
    for c in comments:
        u = await db.get(User, c.user_id)
        d = {col.name: getattr(c, col.name) for col in c.__table__.columns}
        d["author_name"] = u.full_name if u else "Unknown"
        d["author_avatar"] = u.avatar_url if u else None
        items.append(d)
    return {"items": items, "total_count": len(items)}


@router.post("/{task_id}", status_code=status.HTTP_201_CREATED)
async def create_comment(task_id: str, body: CommentCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    task = await db.get(Task, task_id)
    if not task or task.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Task not found"})
    mentions_str = ",".join(body.mentions) if body.mentions else None
    comment = TaskComment(task_id=task_id, user_id=current_user.id, content=body.content, mentions=mentions_str)
    db.add(comment)
    if body.mentions:
        for uid in body.mentions:
            notif = Notification(user_id=uid, title="You were mentioned", body=f"{current_user.full_name} mentioned you in a comment on task: {task.title}", type="message", link_entity_type="task", link_entity_id=task_id)
            db.add(notif)
    await db.commit()
    await db.refresh(comment)
    d = {col.name: getattr(comment, col.name) for col in comment.__table__.columns}
    d["author_name"] = current_user.full_name
    return d


@router.delete("/{comment_id}")
async def delete_comment(comment_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    c = await db.get(TaskComment, comment_id)
    if not c or c.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Comment not found"})
    if c.user_id != current_user.id and current_user.hierarchy_level < 3:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Access denied"})
    c.is_deleted = 1
    await db.commit()
    return {"message": "Deleted"}
