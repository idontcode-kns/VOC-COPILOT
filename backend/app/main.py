import re
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import __version__
from app.api.analytics import router as analytics_router
from app.api.copilot import router as copilot_router
from app.api.events import router as events_router
from app.api.explore import router as explore_router
from app.api.health import router as health_router
from app.api.ingestion import router as ingestion_router
from app.api.problems import router as problems_router
from app.api.products import router as products_router
from app.api.reviews import router as reviews_router
from app.api.search import router as search_router
from app.api.sources import filters_router
from app.api.sources import router as sources_router
from app.api.themes import router as themes_router
from app.config import get_settings
from app.utils.logging import configure_logging, get_logger, log_event
from app.utils.metrics import record_request
from app.utils.ratelimit import SlidingWindowLimiter, client_ip

logger = get_logger("app.request")

# Never rate limited: health probes and the docs landing pages.
EXEMPT_PATHS = {"/", "/health", "/health/live", "/docs", "/redoc", "/openapi.json"}


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level, settings.log_json)
    limiter = SlidingWindowLimiter()

    app = FastAPI(
        title="Copilot Pulse API",
        description="Evidence-backed Voice of Customer intelligence.",
        version=__version__,
    )

    if settings.logfire_token:
        try:  # optional integration: the app must start without it
            import logfire

            logfire.configure(token=settings.logfire_token, service_name="copilot-pulse-api")
            logfire.instrument_fastapi(app)
        except Exception as exc:
            logger.warning("logfire_unavailable", extra={"error_type": type(exc).__name__})

    def guard(request: Request, request_id: str) -> JSONResponse | None:
        """Request-size and rate-limit checks. Returns an error response, or None to proceed."""
        if request.method in ("POST", "PUT", "PATCH"):
            length = request.headers.get("content-length", "")
            if length.isdigit() and int(length) > settings.max_request_body_bytes:
                return JSONResponse(
                    {"detail": "Request body too large", "request_id": request_id},
                    status_code=413,
                )
        if request.method == "OPTIONS" or request.url.path in EXEMPT_PATHS:
            return None
        ip = client_ip(request)
        allowed, retry_after = limiter.check(f"global:{ip}", settings.rate_limit_per_minute)
        if allowed and request.method == "POST" and request.url.path == "/api/copilot/chat":
            allowed, retry_after = limiter.check(
                f"copilot:{ip}", settings.copilot_rate_limit_per_minute
            )
        if not allowed:
            return JSONResponse(
                {"detail": "Rate limit exceeded. Please slow down.", "request_id": request_id},
                status_code=429,
                headers={"Retry-After": str(retry_after)},
            )
        return None

    @app.middleware("http")
    async def request_context(request: Request, call_next):  # type: ignore[no-untyped-def]
        incoming = re.sub(r"[^A-Za-z0-9_-]", "", request.headers.get("x-request-id", ""))[:64]
        request_id = incoming or uuid.uuid4().hex[:12]
        request.state.request_id = request_id
        start = time.perf_counter()
        response = guard(request, request_id)
        if response is None:
            try:
                response = await call_next(request)
            except Exception:
                logger.exception(
                    "request_failed",
                    extra={
                        "request_id": request_id,
                        "method": request.method,
                        "path": request.url.path,
                    },
                )
                response = JSONResponse(
                    {"detail": "Internal server error", "request_id": request_id},
                    status_code=500,
                )
        duration_ms = round((time.perf_counter() - start) * 1000, 1)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time-ms"] = str(duration_ms)
        response.headers["X-Content-Type-Options"] = "nosniff"
        record_request(response.status_code, duration_ms)
        log_event(
            logger,
            "request",
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            status=response.status_code,
            duration_ms=duration_ms,
        )
        return response

    # Added after the request-context middleware so CORS is the outermost layer
    # (rate-limit and error responses still carry CORS headers).
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "Retry-After"],
    )

    app.include_router(health_router)
    app.include_router(products_router)
    app.include_router(reviews_router)
    app.include_router(themes_router)
    app.include_router(problems_router)
    app.include_router(events_router)
    app.include_router(analytics_router)
    app.include_router(search_router)
    app.include_router(ingestion_router)
    app.include_router(copilot_router)
    app.include_router(sources_router)
    app.include_router(filters_router)
    app.include_router(explore_router)

    @app.get("/", include_in_schema=False)
    def root() -> dict[str, str]:
        return {
            "name": "Copilot Pulse API",
            "version": __version__,
            "docs": "/docs",
            "health": "/health",
        }

    return app


app = create_app()