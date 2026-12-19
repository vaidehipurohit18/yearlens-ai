"""FastAPI modular monolith entrypoint for YearLens AI."""

from __future__ import annotations

import logging
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.routes import (
    analytics,
    auth,
    conversations,
    demo,
    feedback,
    insights,
    plans,
    reports,
    sources,
    uploads,
    users,
    workspaces,
)
from app.core.config import Settings, get_settings
from app.core.exceptions import AppError
from app.core.logging import configure_logging, request_id_var
from app.database.session import check_database_health, dispose_engine

logger = logging.getLogger(__name__)


def _error_response(
    *,
    code: str,
    message: str,
    status_code: int,
    details=None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details,
                "request_id": request_id_var.get("-"),
            }
        },
        headers=headers,
    )


def create_app(settings_override: Settings | None = None) -> FastAPI:
    settings = settings_override or get_settings()
    configure_logging("INFO" if settings.is_production else "INFO")

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        issues = settings.validate_production_secrets()
        if issues:
            for issue in issues:
                logger.error("Startup config validation issue: %s", issue)
            raise RuntimeError("Production configuration validation failed: " + "; ".join(issues))
        logger.info(
            "Starting %s (env=%s, db_configured=%s, storage_configured=%s, gemini_configured=%s)",
            settings.app_name,
            settings.app_env,
            settings.is_database_configured,
            settings.is_supabase_storage_configured,
            settings.is_gemini_configured,
        )
        yield
        dispose_engine()
        logger.info("Shutdown complete.")

    app = FastAPI(
        title=f"{settings.app_name} API",
        description=(
            "Backend API for YearLens AI — a Generative AI-powered Year-in-Review Analyst "
            "that separates deterministic facts from AI interpretations and verifies every evidence citation."
        ),
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    if settings.cors_origins_list:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins_list,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            allow_headers=["Content-Type", "X-CSRF-Token", "X-Request-ID"],
        )

    @app.middleware("http")
    async def request_context_middleware(request: Request, call_next):
        rid = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        token = request_id_var.set(rid)
        start = time.perf_counter()
        try:
            response = await call_next(request)
            duration_ms = round((time.perf_counter() - start) * 1000, 1)
            response.headers["X-Request-ID"] = rid
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
            logger.info(
                "%s %s -> %s (%.1fms)",
                request.method,
                request.url.path,
                response.status_code,
                duration_ms,
            )
            return response
        finally:
            request_id_var.reset(token)

    # Consistent error handlers
    @app.exception_handler(AppError)
    async def app_error_handler(_request: Request, exc: AppError):
        return _error_response(
            code=exc.code,
            message=exc.message,
            status_code=exc.status_code,
            details=exc.details,
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(_request: Request, exc: RequestValidationError):
        sanitized = [
            {"loc": list(e.get("loc", [])), "msg": e.get("msg", "Invalid value"), "type": e.get("type", "")}
            for e in exc.errors()
        ]
        return _error_response(
            code="REQUEST_VALIDATION_ERROR",
            message="One or more request fields are invalid.",
            status_code=422,
            details=sanitized,
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(_request: Request, exc: StarletteHTTPException):
        return _error_response(
            code=f"HTTP_{exc.status_code}",
            message=str(exc.detail) if exc.detail else "Request failed.",
            status_code=exc.status_code,
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception):
        logger.exception("Unhandled server error: %s", type(exc).__name__)
        return _error_response(
            code="INTERNAL_SERVER_ERROR",
            message="An unexpected server error occurred.",
            status_code=500,
        )

    # Lightweight health probe (never leaks secrets)
    @app.get("/health", tags=["system"])
    def health():
        db_ok, db_err = check_database_health()
        return {
            "status": "ok" if db_ok else "degraded",
            "app": settings.app_name,
            "env": settings.app_env,
            "database": "connected" if db_ok else f"error:{db_err}",
            "integrations": {
                "supabase_storage_configured": settings.is_supabase_storage_configured,
                "gemini_configured": settings.is_gemini_configured,
                "gemini_model": settings.gemini_model if settings.is_gemini_configured else None,
            },
        }

    # Mount versioned REST API v1
    api_v1 = APIRouter(prefix="/api/v1")
    api_v1.include_router(auth.router)
    api_v1.include_router(users.router)
    api_v1.include_router(workspaces.router)
    api_v1.include_router(sources.router)
    api_v1.include_router(uploads.router)
    api_v1.include_router(analytics.router)
    api_v1.include_router(insights.router)
    api_v1.include_router(conversations.router)
    api_v1.include_router(feedback.router)
    api_v1.include_router(plans.router)
    api_v1.include_router(reports.router)
    api_v1.include_router(demo.router)
    app.include_router(api_v1)

    # Optional same-origin SPA serving for the future React production build
    dist_setting = settings.frontend_dist_dir.strip()
    if dist_setting:
        dist_path = Path(dist_setting)
        if dist_path.is_dir() and (dist_path / "index.html").is_file():
            assets_dir = dist_path / "assets"
            if assets_dir.is_dir():
                app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="frontend-assets")

            @app.get("/{full_path:path}", include_in_schema=False)
            def serve_spa(full_path: str):
                if full_path.startswith(("api/", "docs", "redoc", "openapi.json", "health")):
                    return _error_response(
                        code="RESOURCE_NOT_FOUND",
                        message="The requested resource could not be found.",
                        status_code=404,
                    )
                resolved_root = dist_path.resolve()
                candidate = (resolved_root / full_path).resolve()
                if candidate.is_relative_to(resolved_root) and candidate.is_file():
                    return FileResponse(str(candidate))
                return FileResponse(str(resolved_root / "index.html"))

    return app


app = create_app()
