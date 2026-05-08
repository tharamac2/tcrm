import os, uuid, shutil
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from fastapi.staticfiles import StaticFiles
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.models.user import User
from app.api.deps import get_current_user
from app.core.security import hash_password, verify_password

router = APIRouter(prefix="/profile", tags=["profile"])

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "uploads", "avatars")
os.makedirs(UPLOAD_DIR, exist_ok=True)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_SIZE_MB = 5


class PasswordChange(BaseModel):
    current_password: str
    new_password: str


@router.get("")
async def get_profile(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    from sqlalchemy.orm import selectinload
    result = await db.execute(select(User).options(selectinload(User.role)).where(User.id == current_user.id))
    user = result.scalar_one()
    return {
        "id": user.id, "email": user.email, "full_name": user.full_name,
        "phone": user.phone, "department": user.department, "employee_id": user.employee_id,
        "avatar_url": user.avatar_url, "role": {"id": user.role.id, "name": user.role.name} if user.role else None,
        "hierarchy_level": user.hierarchy_level, "status": user.status,
        "last_login_at": user.last_login_at, "created_at": user.created_at,
    }


@router.post("/avatar")
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail={"code": "INVALID_FILE", "message": "Only JPG, PNG or WebP accepted"})

    content = await file.read()
    if len(content) > MAX_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail={"code": "FILE_TOO_LARGE", "message": f"Max {MAX_SIZE_MB}MB"})

    filename = f"{current_user.id}{ext}"
    filepath = os.path.join(UPLOAD_DIR, filename)
    with open(filepath, "wb") as f:
        f.write(content)

    avatar_url = f"/uploads/avatars/{filename}"
    result = await db.execute(select(User).where(User.id == current_user.id))
    user = result.scalar_one()
    user.avatar_url = avatar_url
    await db.commit()
    return {"avatar_url": avatar_url}


@router.post("/change-password")
async def change_password(
    body: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(select(User).where(User.id == current_user.id))
    user = result.scalar_one()
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail={"code": "WRONG_PASSWORD", "message": "Current password is incorrect"})
    if len(body.new_password) < 8:
        raise HTTPException(status_code=400, detail={"code": "WEAK_PASSWORD", "message": "Password must be at least 8 characters"})
    user.password_hash = hash_password(body.new_password)
    await db.commit()
    return {"message": "Password changed successfully"}
