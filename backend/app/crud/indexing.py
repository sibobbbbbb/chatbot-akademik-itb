from typing import Optional, List
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select
from sqlalchemy.sql.elements import BinaryExpression
from app.models.indexing import IndexingJob


class CRUDIndexing:
    async def get_by_id(self, db: AsyncSession, id: int) -> Optional[IndexingJob]:
        """Retrieve an indexing job by its ID."""
        return await db.get(IndexingJob, id)

    async def get_multi_by_filters(
        self,
        db: AsyncSession,
        *filters: BinaryExpression,
        offset: int = 0,
        limit: int = 100,
    ) -> List[IndexingJob]:
        """Retrieve multiple indexing jobs with pagination and sorting."""
        statement = (
            select(IndexingJob)
            .where(*filters)
            .offset(offset)
            .limit(limit)
            .order_by(IndexingJob.created_at.desc())
        )
        result = await db.exec(statement)
        return result.scalars().all()

    async def create(self, db: AsyncSession, obj_in: IndexingJob) -> IndexingJob:
        """Create a new indexing job record."""
        db.add(obj_in)
        await db.commit()
        await db.refresh(obj_in)
        return obj_in

    async def update(
        self, db: AsyncSession, db_obj: IndexingJob, obj_in: dict
    ) -> IndexingJob:
        """Update an existing indexing job record."""
        for key, value in obj_in.items():
            setattr(db_obj, key, value)
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    async def delete(self, db: AsyncSession, id: int) -> Optional[IndexingJob]:
        """Permanently delete an indexing job record from the database."""
        obj = await db.get(IndexingJob, id)
        if obj:
            await db.delete(obj)
            await db.commit()
        return obj


indexing = CRUDIndexing()
