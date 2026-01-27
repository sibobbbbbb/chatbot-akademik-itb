from fastapi import Depends
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.db import get_session
from app.crud import user as user 
from app.models.user import User

# Current User Dependency (MOCK - TEMPORARY)
async def get_current_user(
    db: AsyncSession = Depends(get_session)
) -> User:
    # TODO: Replace with real JWT token validation
    current_user = await user.get_by_identity_number(db, identity_number="13522142")
    if not current_user:
        # If database is empty (not seeded yet), create a dummy on-the-fly to prevent errors
        current_user = User(
            identity_number="13522142", 
            full_name="Farhan (Mock)", 
            email="mock@itb.ac.id"
        )
        await user.create(db, user)
    
    return current_user