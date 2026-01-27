from typing import Optional
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession
from app.models.user import User

class CRUDUser:
    async def get_by_identity_number(self, db: AsyncSession, identity_number: str) -> Optional[User]:
        """
        Search for a user by identity number.
        """
        statement = select(User).where(User.identity_number == identity_number)
        result = await db.exec(statement)
        return result.first()

    async def create(self, db: AsyncSession, obj_in: User) -> User:
        """
        Create a new user.
        """
        db.add(obj_in)
        await db.commit()
        await db.refresh(obj_in)
        return obj_in

    async def promote_to_admin(self, db: AsyncSession, db_obj: User) -> User:
        """
        Change user status to admin.
        """
        db_obj.is_admin = True
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

user = CRUDUser()