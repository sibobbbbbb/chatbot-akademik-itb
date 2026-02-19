from fastapi import Request
from fastapi.responses import JSONResponse
from app.core.config import settings
import traceback

async def global_exception_handler(request: Request, exc: Exception):
    """
    Catches all unhandled 500 errors and adds CORS headers.
    """
    
    print(f"💥 GLOBAL ERROR CAUGHT: {exc}")
    traceback.print_exc()

    # Get origin
    request_origin = request.headers.get("origin")
    
    headers = {}
    # inject CORS headers if origin is allowed
    if request_origin in settings.ORIGINS:
        headers["Access-Control-Allow-Origin"] = request_origin
        headers["Access-Control-Allow-Credentials"] = "true"

    # Return 500 error wrapped with CORS headers
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred (Unhandled Exception)."},
        headers=headers
    )