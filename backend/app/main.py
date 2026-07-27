"""
FastAPI application factory.
Configures logging, loads config, and mounts all API routers.
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.config.loader import AppConfig, load_config
from app.utils.logging import configure_logging, get_logger

logger = get_logger(__name__)

# Application-level config singleton — loaded once at startup
_app_config: AppConfig | None = None


def get_app_config() -> AppConfig:
    """Returns the loaded AppConfig. Raises if not yet initialized."""
    if _app_config is None:
        raise RuntimeError("Application config not loaded. Startup did not complete.")
    return _app_config


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan: startup and shutdown events."""
    global _app_config

    # ── Startup ──────────────────────────────────────────────
    configure_logging()
    logger.info("job_agent_starting")

    try:
        _app_config = load_config()
        logger.info(
            "startup_complete",
            roles=len(_app_config.roles.roles),
            locations=len(_app_config.locations.enabled_primary()),
            sources=len(_app_config.sources.enabled_sources()),
        )
    except Exception as e:
        logger.error("startup_failed", error=str(e))
        raise

    yield

    # ── Shutdown ─────────────────────────────────────────────
    logger.info("job_agent_shutting_down")


def create_app() -> FastAPI:
    """Creates and configures the FastAPI application."""
    app = FastAPI(
        title="AI Job Search Agent",
        description=(
            "AI-powered job discovery, ranking, and application management. "
            "All external application actions require human approval."
        ),
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # ── Health Check ──────────────────────────────────────────
    @app.get("/health", tags=["System"])
    async def health_check() -> dict:
        """Returns service health status. Used by Docker HEALTHCHECK."""
        config_loaded = _app_config is not None
        return {
            "status": "healthy" if config_loaded else "starting",
            "config_loaded": config_loaded,
            "version": "0.1.0",
        }

    # ── API Routers (mounted as phases are implemented) ───────
    # from app.api.jobs import router as jobs_router
    # from app.api.applications import router as applications_router
    # from app.api.analytics import router as analytics_router
    # from app.api.config import router as config_router
    # app.include_router(jobs_router, prefix="/jobs", tags=["Jobs"])
    # app.include_router(applications_router, prefix="/applications", tags=["Applications"])
    # app.include_router(analytics_router, prefix="/analytics", tags=["Analytics"])
    # app.include_router(config_router, prefix="/config", tags=["Config"])

    # ── Global Exception Handler ──────────────────────────────
    @app.exception_handler(Exception)
    async def global_exception_handler(request, exc: Exception) -> JSONResponse:
        logger.error("unhandled_exception", error=str(exc), path=str(request.url))
        return JSONResponse(
            status_code=500,
            content={"error": "Internal server error", "detail": str(exc)},
        )

    return app


# FastAPI app instance
app = create_app()
