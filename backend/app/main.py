"""Application factory and the ASGI entry point (``app.main:app``)."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import sessionmaker
from starlette.formparsers import MultiPartParser

from app import __version__
from app.api import health, imports
from app.core.config import Settings, get_settings
from app.core.errors import register_error_handlers
from app.core.middleware import MULTIPART_OVERHEAD_BYTES, RequestSizeLimitMiddleware
from app.database import create_database_engine, upgrade_database

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    logging.basicConfig(format="%(levelname)s: %(name)s: %(message)s")
    logging.getLogger("app").setLevel(settings.log_level)

    # Starlette moves uploads over 1 MB to a temporary file on disk. Raising the
    # threshold above the upload limit keeps every accepted file in memory.
    MultiPartParser.spool_max_size = settings.max_upload_bytes + MULTIPART_OVERHEAD_BYTES

    if not settings.cors_origins:
        logger.warning("CORS_ORIGINS is not set, so no website can use this API from a browser")

    engine = create_database_engine(settings.sqlalchemy_url)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        # In production the start command runs the migrations before the server, so a
        # failed migration stops the deploy while the previous version keeps running.
        if not settings.is_production:
            upgrade_database(engine)
        yield
        engine.dispose()

    app = FastAPI(
        title="SmartDesk API",
        version=__version__,
        description=(
            "Imports customer support tickets from CSV, assigns each Open ticket a priority "
            "and keeps a history of the results."
        ),
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.session_factory = sessionmaker(engine, expire_on_commit=False)

    # The last middleware added runs first, so CORS headers also reach size errors.
    app.add_middleware(RequestSizeLimitMiddleware, max_upload_bytes=settings.max_upload_bytes)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
        expose_headers=["Content-Disposition"],
    )

    register_error_handlers(app)
    app.include_router(health.router, prefix="/api")
    app.include_router(imports.router, prefix="/api")

    @app.get("/", include_in_schema=False)
    def open_documentation() -> RedirectResponse:
        return RedirectResponse("/docs")

    return app


app = create_app()
