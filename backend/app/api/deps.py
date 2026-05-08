from typing import Callable
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.security import decode_token
from app.models.user import User

bearer_scheme = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    token = credentials.credentials
    payload = decode_token(token)

    if payload is None or payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_TOKEN", "message": "Invalid or expired token"},
        )

    user_id: str = payload.get("sub", "")
    result = await db.execute(
        select(User).where(User.id == user_id, User.is_deleted == 0)
    )
    user = result.scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "USER_NOT_FOUND", "message": "User not found"},
        )

    if user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "USER_SUSPENDED", "message": "Account is suspended or inactive"},
        )

    return user


def require_level(min_level: int) -> Callable:
    async def dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.hierarchy_level < min_level:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "INSUFFICIENT_LEVEL", "message": f"Requires hierarchy level {min_level}+"},
            )
        return current_user
    return dependency


def require_role(role_name: str) -> Callable:
    async def dependency(
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> User:
        from app.models.role import Role
        from sqlalchemy import select as sel
        result = await db.execute(sel(Role).where(Role.id == current_user.role_id))
        role = result.scalar_one_or_none()
        if role is None or role.name != role_name:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "WRONG_ROLE", "message": f"Requires role: {role_name}"},
            )
        return current_user
    return dependency
