import jwt
import logging
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select
from pydantic import ValidationError

from app.core.config import settings
from app.core.db import get_session
from app.core.security import is_super_admin
from app.models.user import User

logger = logging.getLogger(__name__)

reusable_oauth2 = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/auth/login/microsoft", auto_error=False
)

async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_session),
    token_from_header: str = Depends(reusable_oauth2),
) -> User:
    """Dependency to get current user from JWT token."""

    token = request.cookies.get("access_token")

    if not token:
        token = token_from_header

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated. No token provided.",
        )

    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        token_data = payload.get("sub")

    except (jwt.PyJWTError, ValidationError):
        logger.warning("401 invalid or expired token")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Find user in database
    statement = select(User).where(User.identity_number == token_data)
    result = await db.exec(statement)
    user = result.first()

    if not user:
        logger.warning("401 user not found identity=%s", token_data)
        raise HTTPException(status_code=404, detail="User not found")
    if not user.is_active:
        logger.warning("401 inactive account identity=%s", token_data)
        raise HTTPException(status_code=400, detail="User account is inactive")

    return user

def get_current_admin_user(current_user: User = Depends(get_current_user)) -> User:
    """Dependency for endpoints that require admin access."""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied. This endpoint is for administrators only.",
        )
    return current_user

async def get_current_super_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    """Dependency for endpoints that require super admin access. Checks if the current user is a super admin."""
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized: No user logged in.",
        )

    if not is_super_admin(current_user.identity_number):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: Only Super Admins can perform this action.",
        )

    return current_user
