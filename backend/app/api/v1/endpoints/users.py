from typing import Any
from fastapi import APIRouter, Depends
from app.api import deps
from app.core.security import is_super_admin
from app.models.user import User
from app.schemas.user import UserRead

router = APIRouter()

@router.get("/me", response_model=UserRead)
async def read_user_me(
    current_user: User = Depends(deps.get_current_user),
) -> Any:
    """
    Get current user profile.
    This endpoint returns the profile data of the currently logged-in user.
    """
    # Convert Database Model to Response Schema
    user_data = UserRead.model_validate(current_user)
    
    # Inject Additional Attribute
    user_data.is_super_admin = is_super_admin(current_user.identity_number)
    
    return user_data