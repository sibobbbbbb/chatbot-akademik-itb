import uuid
from typing import Optional
from enum import Enum
from datetime import datetime, timezone
from sqlmodel import Field, SQLModel
from sqlalchemy import Column, DateTime


class AccessLevel(str, Enum):
    PUBLIC = "public"
    DOSEN = "dosen"
    ADMIN = "admin"


class DocumentStatus(str, Enum):
    INDEXING = "INDEXING"
    ACTIVE = "ACTIVE"
    PENDING_SUPERSESSION = "PENDING_SUPERSESSION"
    SUPERSEDED = "SUPERSEDED"
    FAILED = "FAILED"


class Document(SQLModel, table=True):
    __tablename__ = "documents"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)

    # --- Core Metadata ---
    filename: str = Field(nullable=False, description="Original filename")
    name: str = Field(nullable=False, description="Document name/title")
    version: Optional[str] = None
    year: Optional[int] = None
    replaces_id: Optional[str] = Field(default=None, foreign_key="documents.id")
    category: Optional[str] = None
    access_level: AccessLevel = Field(default=AccessLevel.PUBLIC)
    status: DocumentStatus = Field(default=DocumentStatus.INDEXING)
    description: Optional[str] = None

    # Ownership & Timestamps
    uploaded_by: int = Field(foreign_key="users.id")
    uploaded_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
