from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr


class RoleOut(BaseModel):
    id: str
    name: str
    hierarchy_level: int
    permissions: dict
    is_system_role: int

    model_config = {"from_attributes": True}


class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    phone: Optional[str] = None
    department: Optional[str] = None
    employee_id: Optional[str] = None
    avatar_url: Optional[str] = None


class UserCreate(UserBase):
    password: str
    role_id: str
    manager_id: Optional[str] = None


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    department: Optional[str] = None
    employee_id: Optional[str] = None
    avatar_url: Optional[str] = None


class UserStatusUpdate(BaseModel):
    status: str


class UserOut(UserBase):
    id: str
    role_id: str
    hierarchy_level: int
    manager_id: Optional[str] = None
    status: str
    last_login_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    role: Optional[RoleOut] = None

    model_config = {"from_attributes": True}


class UserListResponse(BaseModel):
    items: list[UserOut]
    total_count: int
    has_next: bool


class RoleCreate(BaseModel):
    name: str
    hierarchy_level: int
    permissions: dict = {}


class RoleUpdate(BaseModel):
    permissions: Optional[dict] = None
    name: Optional[str] = None
