from datetime import datetime, timezone
from typing import Optional
from sqlmodel import Field, SQLModel
from sqlalchemy import Column, DateTime


class AcademicContext(SQLModel, table=True):
    __tablename__ = "academic_context"

    id: Optional[int] = Field(default=None, primary_key=True)
    active_year: int = Field(nullable=False)
    active_semester: str = Field(nullable=False, description='e.g. "Ganjil" or "Genap"')
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
