from datetime import datetime, timedelta, timezone
from typing import Any, Union
import jwt
from app.core.config import settings

def create_access_token(
    subject: Union[str, Any], 
    role: str, 
    expires_delta: timedelta = None
) -> str:
    """
    Create a JSON Web Token (JWT) with payload containing sub (NIM/NIP) and role.
    """
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    
    to_encode = {"exp": expire, "sub": str(subject), "role": role}
    
    encoded_jwt = jwt.encode(
        to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM
    )
    return encoded_jwt

def is_super_admin(identity_number: str) -> bool:
    """Checks if the NIM/NIP is included in the super admin list in .env."""
    super_admins_str = settings.SUPER_ADMINS
    if not super_admins_str:
        return False
    super_admins_list = [x.strip() for x in super_admins_str.split(",")]
    return identity_number in super_admins_list