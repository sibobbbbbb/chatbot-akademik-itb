from typing import Optional
from datetime import datetime
from enum import Enum
from sqlmodel import Field, SQLModel

class UserRole(str, Enum):
    STUDENT = "mahasiswa"
    LECTURER = "dosen"
    STAFF = "tendik"

# Model Tabel Database
class User(SQLModel, table=True):
    __tablename__ = "users"

    # Attributes
    id: Optional[int] = Field(default=None, primary_key=True)
    identity_number: str = Field(index=True, unique=True, description="NIM or NIP")
    email: str = Field(unique=True, index=True)
    full_name: str
    role: UserRole = Field(default=UserRole.STUDENT)
    is_admin: bool = Field(default=False)
    is_active: bool = Field(default=True)
    last_login: datetime = Field(default_factory=datetime.utcnow)
    created_at: datetime = Field(default_factory=datetime.utcnow)