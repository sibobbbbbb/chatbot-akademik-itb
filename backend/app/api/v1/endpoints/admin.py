from fastapi import APIRouter, Depends, HTTPException
from sqlmodel.ext.asyncio.session import AsyncSession
from typing import Any

from app import crud
from app.api import deps
from app.core.security import is_super_admin
from app.models.user import User

router = APIRouter()

@router.post("/promote/{target_identity_number}")
async def promote_admin(
    target_identity_number: str,
    db: AsyncSession = Depends(deps.get_session),
    current_user: User = Depends(deps.get_current_user),
) -> Any:
    """
    Promote user to Admin.
    Requires Super Admin privileges.
    """
    # Security Check
    if not is_super_admin(current_user.identity_number):
        raise HTTPException(
            status_code=403,
            detail="Forbidden: Only Super Admins can promote users."
        )
    
    # Get user target 
    user_target = await crud.user.get_by_identity_number(db, identity_number=target_identity_number)
    
    # Handle Error
    if not user_target:
        raise HTTPException(
            status_code=404,
            detail="User not found in database."
        )
    
    if user_target.is_admin:
         return {"message": f"User {user_target.full_name} is already an admin."}

    # Execute changes via CRUD
    updated_user = await crud.user.promote_to_admin(db, db_obj=user_target)

    return {
        "status": "success",
        "message": f"User {updated_user.full_name} ({updated_user.identity_number}) has been promoted to Admin."
    }