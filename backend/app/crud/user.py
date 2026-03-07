from typing import Any, Optional, List
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlalchemy.sql.elements import BinaryExpression

from app.core.security import is_super_admin
from app.models.user import User


class CRUDUser:
    async def get_user_by_filters(
        self, db: AsyncSession, *filters: BinaryExpression
    ) -> Optional[User]:
        """
        Retrieve a single user matching the provided filters.
        """
        statement = select(User).where(*filters)
        result = await db.exec(statement)
        return result.first()

    async def get_multi_by_filters(
        self,
        db: AsyncSession,
        *filters: BinaryExpression,
        offset: int = 0,
        limit: int = 100,
    ) -> List[User]:
        """Retrieve multiple Users with pagination and sorting."""
        statement = (
            select(User)
            .where(*filters)
            .offset(offset)
            .limit(limit)
            .order_by(User.is_admin.desc())
        )
        result = await db.exec(statement)
        return result.all()

    async def create(self, db: AsyncSession, obj_in: User) -> User:
        """
        Create a new user.
        """
        if is_super_admin(obj_in.identity_number):
            obj_in.is_admin = True

        db.add(obj_in)
        await db.commit()
        await db.refresh(obj_in)
        return obj_in

    async def update(self, db: AsyncSession, db_obj: User, obj_in: dict | Any) -> User:
        """
        Update an existing user record.
        """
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

    async def promote_to_admin(self, db: AsyncSession, db_obj: User) -> User:
        """
        Change user status to admin.
        """
        db_obj.is_admin = True
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    async def demote_from_admin(self, db: AsyncSession, db_obj: User) -> User:
        """
        Change user status to non-admin.
        """
        db_obj.is_admin = False
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    async def delete(self, db: AsyncSession, id: int) -> Optional[User]:
        """
        Permanently delete a user record from the database.
        """
        obj = await db.get(User, id)
        if obj:
            await db.delete(obj)
            await db.commit()
        return obj


user = CRUDUser()
