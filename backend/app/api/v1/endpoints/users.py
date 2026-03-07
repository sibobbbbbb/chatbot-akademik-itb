from fastapi import APIRouter, Depends
from app.api import deps
from app.models.user import User
from app.core.security import is_super_admin
router = APIRouter()


@router.get("/me")
async def read_user_me(current_user: User = Depends(deps.get_current_user)):
    """
    Get the profile data of the currently logged-in user.
    """
    return {
        "id": current_user.id,
        "email": current_user.email,
        "identity_number": current_user.identity_number,
        "full_name": current_user.full_name,
        "role": current_user.role,
        "is_admin": current_user.is_admin,
        "is_super_admin": is_super_admin(current_user.identity_number),
    }
