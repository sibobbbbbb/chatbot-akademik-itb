from pydantic import BaseModel
from datetime import datetime
from app.models.user import UserRole

# Base Schema
class UserBase(BaseModel):
    identity_number: str
    email: str
    full_name: str
    role: UserRole

# Schema for response
class UserRead(UserBase):
    id: int
    is_admin: bool
    is_active: bool
    is_super_admin: bool = False
    last_login: datetime

    class Config:
        from_attributes = True