"""
CivicLens AI — Main Application Entry Point
Autonomous Civic Intelligence Agent for India

Built with:
  • FastAPI (async Python backend)
  • SQLAlchemy 2.0 (async ORM)
  • APScheduler (autonomous crawling)
  • BeautifulSoup (HTML parsing)
  • React + TailwindCSS (frontend)
  
Optimized for AMD EPYC deployment.
"""

import logging
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from time import monotonic, perf_counter
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse

from app.core.config import settings
from app.core.database import init_db
from app.agents.scheduler import start_scheduler, stop_scheduler

# Import API routers
from app.api.auth import router as auth_router
from app.api.schemes import router as schemes_router
from app.api.alerts import router as alerts_router
from app.api.chat import router as chat_router
from app.api.admin import router as admin_router
from app.api.validate import router as validate_router
from app.api.tracking import router as tracking_router

# ── Logging ──────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(name)-28s │ %(levelname)-7s │ %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("civiclens")

# Sliding-window in-memory buckets keyed by client IP.
_rate_limit_buckets = defaultdict(deque)


def _get_client_ip(request: Request) -> str:
    if settings.TRUST_PROXY_HEADERS:
        xff = request.headers.get("x-forwarded-for")
        if xff:
            return xff.split(",")[0].strip()
        x_real = request.headers.get("x-real-ip")
        if x_real:
            return x_real.strip()
    return request.client.host if request.client else "unknown"


# ── Lifespan ─────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle manager."""
    logger.info("🚀 CivicLens AI starting up...")
    await init_db()
    logger.info("✅ Database initialized")

    start_scheduler()
    logger.info("✅ Scheduler started")

    yield  # Application is running

    stop_scheduler()
    logger.info("👋 CivicLens AI shutting down")


# ── FastAPI App ──────────────────────────────────────────────
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Autonomous Civic Intelligence Agent for India — Scans government portals, structures information, and delivers personalized civic dashboards.",
    lifespan=lifespan,
)

# ── CORS ─────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def production_hardening_middleware(request: Request, call_next):
    """Adds rate limiting, request IDs, and secure response headers."""
    start_time = perf_counter()
    request_id = request.headers.get("x-request-id") or str(uuid4())
    client_ip = _get_client_ip(request)
    path = request.url.path

    if settings.RATE_LIMIT_ENABLED and not path.startswith("/docs") and not path.startswith("/openapi"):
        now = monotonic()
        bucket = _rate_limit_buckets[client_ip]
        while bucket and (now - bucket[0]) > 60:
            bucket.popleft()

        if len(bucket) >= settings.RATE_LIMIT_REQUESTS_PER_MINUTE:
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Rate limit exceeded. Please retry in 60 seconds.",
                    "request_id": request_id,
                },
                headers={
                    "X-Request-ID": request_id,
                    "Retry-After": "60",
                },
            )
        bucket.append(now)

    response = await call_next(request)
    duration_ms = (perf_counter() - start_time) * 1000

    response.headers["X-Request-ID"] = request_id
    response.headers["X-Response-Time"] = f"{duration_ms:.2f}ms"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), camera=(), microphone=()"

    logger.info(
        "REQ %s %s %s %s %.2fms",
        request.method,
        path,
        response.status_code,
        client_ip,
        duration_ms,
    )
    return response

# ── Routes ───────────────────────────────────────────────────
app.include_router(auth_router)
app.include_router(schemes_router)
app.include_router(alerts_router)
app.include_router(chat_router)
app.include_router(admin_router)
app.include_router(validate_router)
app.include_router(tracking_router)


@app.get("/", tags=["Root"])
async def root():
    """Health check and API info."""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "operational",
        "description": "Autonomous Civic Intelligence Agent for India",
        "endpoints": {
            "docs": "/docs",
            "auth": "/api/auth",
            "dashboard": "/api/dashboard",
            "schemes": "/api/schemes",
            "alerts": "/api/alerts",
            "chat": "/api/ask",
            "admin": "/api/admin",
            "validate": "/api/validate",
            "tracking": "/api/subscribe",
            "notifications": "/api/notifications",
        },
    }


@app.get("/health", tags=["Root"])
async def health_check():
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "guards": {
            "rate_limit_enabled": settings.RATE_LIMIT_ENABLED,
            "requests_per_minute": settings.RATE_LIMIT_REQUESTS_PER_MINUTE,
            "security_headers": True,
            "request_id": True,
        },
    }


@app.get("/api/health", include_in_schema=False)
async def health_check_api_alias():
    """Alias used by frontend API proxy for consistent environment behavior."""
    return await health_check()
