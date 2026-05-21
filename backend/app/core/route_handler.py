import re
import time
import json  # noqa
from typing import Callable, Optional
from fastapi import Request, Response
from fastapi.routing import APIRoute
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlalchemy.orm import sessionmaker

from app.core.db import engine
from app.crud.audit import audit
from app.core.config import settings
from jose import jwt, JWTError

# (method, path_regex) → resource_action label
_RESOURCE_ACTION_MAP = [
    ("POST",   r".*/admin/documents/upload$",           "UPLOAD_DOCUMENT"),
    ("DELETE", r".*/admin/documents/[^/]+$",            "DELETE_DOCUMENT"),
    ("PATCH",  r".*/admin/documents/[^/]+$",            "UPDATE_DOCUMENT"),
    ("GET",    r".*/admin/documents/[^/]+$",            "VIEW_DOCUMENT"),
    ("GET",    r".*/admin/documents$",                  "VIEW_DOCUMENTS"),
    ("POST",   r".*/admin/promote/[^/]+$",              "PROMOTE_ADMIN"),
    ("POST",   r".*/admin/demote/[^/]+$",               "DEMOTE_ADMIN"),
    ("GET",    r".*/admin/users$",                      "VIEW_USERS"),
    ("GET",    r".*/admin/audit-logs$",                 "VIEW_AUDIT_LOGS"),
    ("GET",    r".*/admin/indexing/[^/]+$",             "VIEW_INDEXING_JOB"),
    ("GET",    r".*/admin/indexing$",                   "VIEW_INDEXING_JOBS"),
]


def _derive_resource_action(method: str, path: str) -> Optional[str]:
    for m, pattern, label in _RESOURCE_ACTION_MAP:
        if method == m and re.match(pattern, path):
            return label
    return None


# Custom handler to record audit logs
class AuditLogRoute(APIRoute):
    def get_route_handler(self) -> Callable:
        original_route_handler = super().get_route_handler()

        async def custom_route_handler(request: Request) -> Response:
            # Default
            user_identity = "ANONYMOUS"
            
            # Get User Identity
            token = request.cookies.get("access_token")
            if not token:
                auth_header = request.headers.get("Authorization")
                if auth_header and auth_header.startswith("Bearer "):
                    token = auth_header.split(" ")[1]
            
            if token:
                try:
                    payload = jwt.decode(
                        token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
                    )
                    user_identity = str(payload.get("sub", "UNKNOWN_USER"))
                except JWTError:
                    user_identity = "INVALID_TOKEN"
                except Exception:
                    user_identity = "DECODE_ERROR"

            # Record request start time
            start_time = time.time()
            status_text = "FAILED"
            status_code = 500
            details = "Unknown error"

            # Execute The Request
            try:
                response: Response = await original_route_handler(request)
                status_code = response.status_code
                status_text = "SUCCESS" if 200 <= status_code < 400 else "FAILED"
                details = f"Status Code: {status_code}"

            except Exception as e:
                status_text = "ERROR"
                details = str(e)
                raise e

            finally:
                process_time = time.time() - start_time
                try:
                    async_session = sessionmaker(
                        engine, class_=AsyncSession, expire_on_commit=False
                    )
                    async with async_session() as db:
                        await audit.create(
                            db=db,
                            action=request.method.upper(),
                            resource_action=_derive_resource_action(request.method.upper(), request.url.path),
                            endpoint=request.url.path,
                            user_identity=str(user_identity),
                            status=status_text,
                            details=f"{details} | Duration: {process_time:.3f}s",
                        )
                except Exception as audit_err:
                    import logging as _logging
                    _logging.getLogger(__name__).error(
                        "AUDIT LOG FAILED — %s %s user=%s status=%s: %s",
                        request.method, request.url.path, user_identity, status_text, audit_err,
                    )

            return response

        return custom_route_handler
