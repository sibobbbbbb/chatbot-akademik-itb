import logging
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Request, HTTPException
from sqlmodel.ext.asyncio.session import AsyncSession
from fastapi_sso.sso.microsoft import MicrosoftSSO
from fastapi.responses import RedirectResponse, JSONResponse

from app.core.config import settings
from app.core.db import get_session
from app.core.security import create_access_token
from app.models.user import User, UserRole
from app import crud

router = APIRouter()
logger = logging.getLogger(__name__)

# Initialize SSO configuration
microsoft_sso = MicrosoftSSO(
    client_id=settings.MICROSOFT_CLIENT_ID,
    client_secret=settings.MICROSOFT_CLIENT_SECRET,
    tenant=settings.MICROSOFT_TENANT,
    redirect_uri=f"{settings.BASE_URL}{settings.API_V1_STR}/auth/callback/microsoft",
    allow_insecure_http=settings.ENVIRONMENT == "development",
)


@router.get("/login/microsoft")
async def login_microsoft():
    """Redirect user to Microsoft login page."""
    with microsoft_sso:
        return await microsoft_sso.get_login_redirect()


@router.get("/callback/microsoft")
async def callback_microsoft(request: Request, db: AsyncSession = Depends(get_session)):
    """Handle Microsoft callback, process user data, and issue internal JWT."""
    
    # Microsoft SSO verification
    logger.info("SSO callback received")
    try:
        with microsoft_sso:
            user_sso = await microsoft_sso.verify_and_process(request)
    except Exception as e:
        logger.error("SSO authentication failed: %s", e)
        raise HTTPException(
            status_code=400, detail=f"SSO Authentication failed: {str(e)}"
        )

    if not user_sso or not user_sso.email:
        logger.error("SSO returned no email")
        raise HTTPException(
            status_code=400, detail="Unable to retrieve email from SSO provider"
        )

    # Role assignment berdasarkan email domain ITB.
    #   nim@mahasiswa.itb.ac.id  → STUDENT
    #   nama@itb.ac.id            → LECTURER 
    #   nama@staf.itb.ac.id       → STAFF     (tendik)
    #   *@*.itb.ac.id (lainnya)  → STAFF     (fallback aman)
    email_parts = user_sso.email.split("@")
    identity_number = email_parts[0]
    domain = email_parts[1].lower() if len(email_parts) > 1 else ""

    if "mahasiswa" in domain:
        role = UserRole.STUDENT
    elif domain == "itb.ac.id":
        role = UserRole.LECTURER
    elif "staf" in domain or "tendik" in domain:
        role = UserRole.STAFF
    else:
        role = UserRole.STAFF
    
    user = await crud.user.get_user_by_filters(
        db, (User.identity_number == identity_number) | (User.email == user_sso.email)
    )

    if not user:
        user = await crud.user.create(
            db,
            obj_in=User(
                identity_number=identity_number,
                email=user_sso.email,
                full_name=user_sso.display_name or "New User",
                role=role,
                is_admin=False,
            ),
        )
        logger.info("new user registered identity=%s role=%s", identity_number, role)
    else:
        update_data = {
            "full_name": user_sso.display_name or user.full_name,
            "email": user_sso.email,
            "last_login": datetime.now(timezone.utc),
        }
        user = await crud.user.update(db, db_obj=user, obj_in=update_data)
        logger.info("login identity=%s role=%s", identity_number, role)

    # Issue internal JWT token
    access_token = create_access_token(
        subject=user.identity_number, role=user.role.value
    )

    response = RedirectResponse(url=settings.ORIGINS[0])

    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=settings.ENVIRONMENT != "development",
        samesite="lax",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )

    return response


@router.post("/test-token")
async def get_test_token(db: AsyncSession = Depends(get_session)):
    """Issue a JWT for a fixed test user. Only for development/testing purposes."""
    if settings.ENVIRONMENT != "development":
        raise HTTPException(status_code=404, detail="Not found")

    test_identity = "13521001"
    test_email = "13521001@mahasiswa.itb.ac.id"

    user = await crud.user.get_user_by_filters(
        db, User.identity_number == test_identity
    )
    if not user:
        user = await crud.user.create(
            db,
            obj_in=User(
                identity_number=test_identity,
                email=test_email,
                full_name="Test Student",
                role=UserRole.STUDENT,
                is_admin=False,
            ),
        )

    access_token = create_access_token(
        subject=user.identity_number, role=user.role.value
    )
    return {"access_token": access_token}


@router.post("/logout")
async def logout(request: Request):
    """Endpoint to delete cookie on logout."""
    token = request.cookies.get("access_token")
    if token:
        from jose import jwt, JWTError
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
            identity = payload.get("sub", "unknown")
            logger.info("logout identity=%s", identity)
        except JWTError:
            logger.info("logout (unreadable token)")
    response = JSONResponse(content={"message": "Logout successful"})
    response.delete_cookie("access_token", httponly=True, samesite="lax")
    return response
