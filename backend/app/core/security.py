from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from app.core.config import settings


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def _create_token(subject: str, hierarchy_level: int, token_type: str, expiry: timedelta) -> str:
    expire = datetime.now(timezone.utc) + expiry
    payload = {
        "sub": subject,
        "level": hierarchy_level,
        "type": token_type,
        "exp": expire,
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_access_token(user_id: str, hierarchy_level: int) -> str:
    return _create_token(
        subject=user_id,
        hierarchy_level=hierarchy_level,
        token_type="access",
        expiry=timedelta(minutes=settings.JWT_ACCESS_EXPIRY_MINUTES),
    )


def create_refresh_token(user_id: str, hierarchy_level: int) -> str:
    return _create_token(
        subject=user_id,
        hierarchy_level=hierarchy_level,
        token_type="refresh",
        expiry=timedelta(days=settings.JWT_REFRESH_EXPIRY_DAYS),
    )


def decode_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return payload
    except JWTError:
        return None
