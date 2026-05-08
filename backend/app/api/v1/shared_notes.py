from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.models.shared_note import SharedNote
from app.models.user import User
from app.api.deps import get_current_user

router = APIRouter(prefix="/notes", tags=["notes"])


class NoteUpsert(BaseModel):
    entity_type: str
    entity_id: str
    content: str


@router.get("")
async def get_notes(entity_type: str, entity_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    result = await db.execute(select(SharedNote).where(SharedNote.entity_type == entity_type, SharedNote.entity_id == entity_id).order_by(SharedNote.created_at.asc()))
    notes = result.scalars().all()
    items = []
    for n in notes:
        creator = await db.get(User, n.created_by)
        d = {c.name: getattr(n, c.name) for c in n.__table__.columns}
        d["author_name"] = creator.full_name if creator else "Unknown"
        items.append(d)
    return {"items": items}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_note(body: NoteUpsert, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    note = SharedNote(entity_type=body.entity_type, entity_id=body.entity_id, content=body.content, created_by=current_user.id)
    db.add(note)
    await db.commit()
    await db.refresh(note)
    return {c.name: getattr(note, c.name) for c in note.__table__.columns}


@router.put("/{note_id}")
async def update_note(note_id: str, body: NoteUpsert, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    note = await db.get(SharedNote, note_id)
    if not note:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Note not found"})
    note.content = body.content
    note.updated_by = current_user.id
    await db.commit()
    await db.refresh(note)
    return {c.name: getattr(note, c.name) for c in note.__table__.columns}


@router.delete("/{note_id}")
async def delete_note(note_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    note = await db.get(SharedNote, note_id)
    if not note:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Note not found"})
    await db.delete(note)
    await db.commit()
    return {"message": "Deleted"}
