from typing import List, Optional, Any
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlalchemy.sql.elements import BinaryExpression
from app.models.document import Document


class CRUDDocument:
    async def get_by_id(self, db: AsyncSession, id: str) -> Optional[Document]:
        """Retrieve a document by its ID."""
        return await db.get(Document, id)

    async def get_multi_by_filters(
        self,
        db: AsyncSession,
        *filters: BinaryExpression,
        offset: int = 0,
        limit: int = 100,
    ) -> List[Document]:
        """Retrieve multiple documents matching the provided filters with pagination."""
        statement = (
            select(Document)
            .where(*filters)
            .offset(offset)
            .limit(limit)
            .order_by(Document.uploaded_at.desc())
        )
        result = await db.exec(statement)
        return result.scalars().all()

    async def create(self, db: AsyncSession, obj_in: Document) -> Document:
        """Create a new document record."""
        db.add(obj_in)
        await db.commit()
        await db.refresh(obj_in)
        return obj_in

    async def update(
        self, db: AsyncSession, db_obj: Document, obj_in: dict | Any
    ) -> Document:
        """Update an existing document record."""
        if isinstance(obj_in, dict):
            update_data = obj_in
        else:
            update_data = (
                obj_in.model_dump(exclude_unset=True)
                if hasattr(obj_in, "model_dump")
                else obj_in.dict(exclude_unset=True)
            )

        for field, value in update_data.items():
            if hasattr(db_obj, field):
                setattr(db_obj, field, value)

        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    async def delete(self, db: AsyncSession, id: str) -> Optional[Document]:
        """Permanently delete a document record from the database."""
        obj = await db.get(Document, id)
        if obj:
            await db.delete(obj)
            await db.commit()
        return obj

document = CRUDDocument()
