from typing import Optional
from datetime import datetime, timezone
from sqlalchemy import Column, DateTime
from sqlmodel import Field, SQLModel

class AuditLog(SQLModel, table=True):
    __tablename__ = "audit_logs"

    # Attribut
    id: Optional[int] = Field(default=None, primary_key=True)
    action: str = Field(index=True)
    endpoint: str
    user_identity: str = Field(index=True, default="ANONYMOUS")
    status: str = Field(default="SUCCESS")
    details: Optional[str] = Field(default=None)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), sa_column=Column(DateTime(timezone=True), nullable=False))