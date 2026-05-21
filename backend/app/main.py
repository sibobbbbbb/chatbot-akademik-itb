import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from app.api.v1.api import api_router
from app.core.config import settings
from app.core.global_exception_handler import global_exception_handler
from app.core.logging import setup_logging

setup_logging()

_req_logger = logging.getLogger("app.request")


class _SeparatorMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        _req_logger.info("── %s %s", request.method, request.url.path)
        return await call_next(request)


app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json"
)

app.add_middleware(_SeparatorMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(Exception)
async def exception_handler(request, exc):
    return await global_exception_handler(request, exc)

app.include_router(api_router, prefix=settings.API_V1_STR)

@app.get("/")
def read_root():
    return {"status": "ok", "version": "v1"}