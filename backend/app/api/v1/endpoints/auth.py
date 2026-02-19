from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Request, HTTPException
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select
from fastapi_sso.sso.microsoft import MicrosoftSSO
from fastapi.responses import RedirectResponse, JSONResponse

from app.core.config import settings
from app.core.db import get_session
from app.models.user import User, UserRole
from app.core.security import create_access_token, is_super_admin

router = APIRouter()

# Initialize SSO configuration
microsoft_sso = MicrosoftSSO(
    client_id=settings.MICROSOFT_CLIENT_ID,
    client_secret=settings.MICROSOFT_CLIENT_SECRET,
    tenant=settings.MICROSOFT_TENANT,
    redirect_uri=f"{settings.BASE_URL}{settings.API_V1_STR}/auth/callback/microsoft",
    allow_insecure_http=settings.ENVIRONMENT == "development"
)

@router.get("/login/microsoft")
async def login_microsoft():
    """Redirect user to Microsoft login page."""
    with microsoft_sso:
        return await microsoft_sso.get_login_redirect()

@router.get("/callback/microsoft")
async def callback_microsoft(request: Request, db: AsyncSession = Depends(get_session)):
    """Handle Microsoft callback, process user data, and issue internal JWT."""
    try:
        with microsoft_sso:
            user_sso = await microsoft_sso.verify_and_process(request)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"SSO Authentication failed: {str(e)}")

    if not user_sso or not user_sso.email:
        raise HTTPException(status_code=400, detail="Unable to retrieve email from SSO provider")

    # Extract NIM/NIP from email
    # TODO: Implement more robust parsing logic
    email_parts = user_sso.email.split("@")
    identity_number = email_parts[0]

    statement = select(User).where(User.email == user_sso.email)
    result = await db.exec(statement)
    user = result.one_or_none()
    
    if not user:
        # If new user logging in via SSO for the first time, create new record
        # TODO: Implement more robust role assignment logic based on email domain or other attributes
        auto_role = UserRole.STAFF if is_super_admin(identity_number) else UserRole.STUDENT
        
        user = User(
            identity_number=identity_number,
            email=user_sso.email,
            full_name=user_sso.display_name or "New User",
            role=auto_role,
            is_admin=is_super_admin(identity_number)
        )
        db.add(user)
    else:
        # If user exists, just update last_login
        user.last_login = datetime.now(timezone.utc)
        
    await db.commit()
    await db.refresh(user)
    
    # Issue internal JWT token
    access_token = create_access_token(
        subject=user.identity_number, role=user.role.value
    )
    
    response = RedirectResponse(url=settings.ORIGINS[0]) # redirect to frontend
    
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=settings.ENVIRONMENT != "development",
        samesite="lax",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )
    
    return response

@router.post("/logout")
async def logout():
    """Endpoint to delete cookie on logout."""
    response = JSONResponse(content={"message": "Logout successful"})
    response.delete_cookie("access_token", httponly=True, samesite="lax")
    return response