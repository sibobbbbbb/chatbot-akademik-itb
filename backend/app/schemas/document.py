from typing import Optional
from pydantic import BaseModel
from app.models.document import AccessLevel

class DocumentUpdate(BaseModel):
    """Schema for updating document metadata."""
    name: Optional[str] = None
    version: Optional[str] = None
    year: Optional[int] = None
    category: Optional[str] = None
    access_level: Optional[AccessLevel] = None
    description: Optional[str] = None