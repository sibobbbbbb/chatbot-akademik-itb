from typing import Optional
from datetime import datetime, timezone
from enum import Enum
from sqlmodel import SQLModel, Field
from sqlalchemy import Column, DateTime


class JobStatus(str, Enum):
    PENDING = "pending"
    EXTRACTING = "extracting"
    CHUNKING = "chunking"
    EMBEDDING = "embedding"
    STORING = "storing"
    DONE = "done"
    FAILED = "failed"


class IndexingJob(SQLModel, table=True):
    """Model to track the status of document indexing jobs."""

    __tablename__ = "indexing_jobs"

    id: Optional[int] = Field(default=None, primary_key=True)
    document_id: str = Field(
        foreign_key="documents.id", 
        ondelete="CASCADE"
    )
    status: JobStatus = Field(default=JobStatus.PENDING)
    total_chunks: int = Field(default=0)
    done_chunks: int = Field(default=0)
    progress_pct: float = Field(default=0.0)
    error_msg: Optional[str] = None
    
    started_at: Optional[datetime] = Field(
        default_factory=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )
    finished_at: Optional[datetime] = Field(
        default_factory=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
