import logging
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.agent.memory import router as memory_router
from app.approvals.routes import router as approvals_router
from app.audit.routes import router as audit_router
from app.auth.routes import router as auth_router
from app.config import settings
from app.database import init_db
from app.routes import router as api_router
from app.security.rate_limit import api_limiter, client_key
from app.tools import register_default_tools
from app.utils.errors import MehmetOSError
from app.websocket.routes import router as websocket_router
from app.tools.browser_tools import browser_automation


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("mehmets_os")

settings.validate_runtime()
register_default_tools()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    init_db()
    try:
        yield
    finally:
        browser_automation.shutdown()


app = FastAPI(
    title="MehmetOS - Secure Personal AI Computer Agent",
    version="0.1.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.effective_allowed_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
)


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next: object) -> object:
    if request.url.path != "/health" and not api_limiter.check(client_key(request)):
        return JSONResponse(status_code=429, content={"error": "rate_limit", "message": "Rate limit exceeded"})
    return await call_next(request)  # type: ignore[misc]


@app.exception_handler(MehmetOSError)
async def handle_known_error(_: Request, exc: MehmetOSError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"error": exc.code, "message": exc.message})


@app.exception_handler(Exception)
async def handle_unknown_error(_: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled backend error", exc_info=exc)
    return JSONResponse(status_code=500, content={"error": "internal_error", "message": "Unexpected server error"})


@app.get("/health", tags=["health"])
def health() -> dict[str, object]:
    return {
        "status": "ok",
        "bind_host": settings.host,
        "remote_mode": settings.enable_remote_mode,
        "security_mode": settings.security_mode,
    }


app.include_router(auth_router)
app.include_router(api_router)
app.include_router(approvals_router)
app.include_router(audit_router)
app.include_router(memory_router)
app.include_router(websocket_router)
