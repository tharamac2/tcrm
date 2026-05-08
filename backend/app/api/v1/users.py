from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from app.core.database import get_db
from app.core.security import hash_password
from app.models.user import User
from app.models.role import Role
from app.schemas.user import (
    UserCreate, UserUpdate, UserStatusUpdate, UserOut, UserListResponse,
    RoleCreate, RoleUpdate, RoleOut,
)
from app.api.deps import get_current_user, require_level
from app.services.notification_service import write_activity

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=UserListResponse)
async def list_users(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> UserListResponse:
    q = select(User).options(selectinload(User.role)).where(User.is_deleted == 0)
    if current_user.hierarchy_level < 3:
        q = q.where(User.manager_id == current_user.id)
    count_result = await db.execute(select(func.count()).select_from(q.subquery()))
    total = count_result.scalar_one()
    result = await db.execute(q.offset((page - 1) * limit).limit(limit))
    users = result.scalars().all()
    return UserListResponse(items=list(users), total_count=total, has_next=(page * limit) < total)


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def create_user(
    body: UserCreate,
    current_user: User = Depends(require_level(3)),
    db: AsyncSession = Depends(get_db),
) -> User:
    existing = await db.execute(select(User).where(User.email == body.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail={"code": "EMAIL_EXISTS", "message": "Email already registered"})

    role_result = await db.execute(select(Role).where(Role.id == body.role_id))
    role = role_result.scalar_one_or_none()
    if role is None:
        raise HTTPException(status_code=404, detail={"code": "ROLE_NOT_FOUND", "message": "Role not found"})

    user = User(
        email=body.email,
        password_hash=hash_password(body.password),
        full_name=body.full_name,
        phone=body.phone,
        department=body.department,
        employee_id=body.employee_id,
        avatar_url=body.avatar_url,
        role_id=body.role_id,
        hierarchy_level=role.hierarchy_level,
        manager_id=body.manager_id,
    )
    db.add(user)
    await db.flush()
    await write_activity(db, current_user.id, "user.create", "user", user.id, {"email": user.email})
    await db.commit()
    await db.refresh(user)
    return user


@router.get("/{user_id}", response_model=UserOut)
async def get_user(
    user_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> User:
    if current_user.id != user_id and current_user.hierarchy_level < 3:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Access denied"})
    result = await db.execute(
        select(User).options(selectinload(User.role)).where(User.id == user_id, User.is_deleted == 0)
    )
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "User not found"})
    return user


@router.put("/{user_id}", response_model=UserOut)
async def update_user(
    user_id: str,
    body: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> User:
    if current_user.id != user_id and current_user.hierarchy_level < 3:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Access denied"})
    result = await db.execute(select(User).where(User.id == user_id, User.is_deleted == 0))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "User not found"})
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    await write_activity(db, current_user.id, "user.update", "user", user.id, {})
    await db.commit()
    await db.refresh(user)
    return user


@router.patch("/{user_id}/status")
async def update_user_status(
    user_id: str,
    body: UserStatusUpdate,
    current_user: User = Depends(require_level(4)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(select(User).where(User.id == user_id, User.is_deleted == 0))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "User not found"})
    user.status = body.status
    await write_activity(db, current_user.id, "user.status_change", "user", user.id, {"status": body.status})
    await db.commit()
    return {"message": "Status updated"}


@router.get("/{user_id}/team", response_model=UserListResponse)
async def get_team(
    user_id: str,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> UserListResponse:
    q = select(User).where(User.manager_id == user_id, User.is_deleted == 0)
    count_result = await db.execute(select(func.count()).select_from(q.subquery()))
    total = count_result.scalar_one()
    result = await db.execute(q.offset((page - 1) * limit).limit(limit))
    users = result.scalars().all()
    return UserListResponse(items=list(users), total_count=total, has_next=(page * limit) < total)


roles_router = APIRouter(prefix="/roles", tags=["roles"])


@roles_router.get("", response_model=list[RoleOut])
async def list_roles(
    current_user: User = Depends(require_level(3)),
    db: AsyncSession = Depends(get_db),
) -> list[Role]:
    result = await db.execute(select(Role))
    return list(result.scalars().all())


@roles_router.post("", response_model=RoleOut, status_code=status.HTTP_201_CREATED)
async def create_role(
    body: RoleCreate,
    current_user: User = Depends(require_level(4)),
    db: AsyncSession = Depends(get_db),
) -> Role:
    role = Role(**body.model_dump())
    db.add(role)
    await db.commit()
    await db.refresh(role)
    return role


@roles_router.put("/{role_id}", response_model=RoleOut)
async def update_role(
    role_id: str,
    body: RoleUpdate,
    current_user: User = Depends(require_level(4)),
    db: AsyncSession = Depends(get_db),
) -> Role:
    result = await db.execute(select(Role).where(Role.id == role_id))
    role = result.scalar_one_or_none()
    if role is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Role not found"})
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(role, field, value)
    await db.commit()
    await db.refresh(role)
    return role
