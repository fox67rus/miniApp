"""FastAPI application: health check, calculator catalog, and Mini App static files."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.api.routes.admin import router as admin_router
from app.api.routes.calculator import router as calculator_router
from app.api.routes.me import router as me_router
from app.api.routes.requests import router as requests_router
from app.api.schemas import HealthErrorResponse, HealthResponse
from app.config import get_settings
from app.db.base import dispose_engine, get_session_factory

settings = get_settings()
logging.basicConfig(level=settings.log_level)
logger = logging.getLogger(__name__)
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Dispose the database engine on shutdown."""
    yield
    await dispose_engine()


app = FastAPI(title="Telegram Mini App", version="0.1.0", lifespan=lifespan)
app.include_router(calculator_router)
app.include_router(me_router)
app.include_router(requests_router)
app.include_router(admin_router)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
async def mini_app_index() -> FileResponse:
    """Serve the Mini App HTML shell."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse | JSONResponse:
    """Check process liveness and PostgreSQL availability."""
    try:
        session_factory = get_session_factory()
        async with session_factory() as session:
            await session.execute(text("SELECT 1"))
    except Exception:
        logger.exception("Database health check failed")
        payload = HealthErrorResponse()
        return JSONResponse(status_code=503, content=payload.model_dump())
    return HealthResponse()
