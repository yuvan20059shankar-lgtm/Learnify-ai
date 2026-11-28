"""
Learnify AI 2.0 FastAPI Application
"""
import logging
import time
import uuid
from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from app.core.config import settings
from app.core.database import engine, Base, SessionLocal

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("learnify.api")
import app.models  # Ensures all models are registered with Base metadata
from app.routers import (
    auth,
    dashboard,
    students,
    subjects,
    study_plans,
    tasks,
    analytics,
    notifications,
    ai_tutor,
    documents,
    notes,
    questions,
    problems,
    feedback,
    flashcards,
    mindmaps
)
from app.routers.learning_brain import learning_brain_routers
from app.routers import academic_intelligence, examination, knowledge_base
from app.routers.career import career_routers
from app.routers.v1_foundation import v1_foundation_routers

# Initialize database schema tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="2.0.0",
    description="Universal 24/7 AI-Powered Student Learning Platform & Personalized Knowledge Engine",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# CORS Middleware Configuration
_is_prod = settings.ENVIRONMENT.strip().lower() == "production"
if _is_prod and "super-secret-jwt-key" in settings.SECRET_KEY:
    logger.critical("SECURITY WARNING: Default SECRET_KEY is active in production! Set a strong SECRET_KEY env var.")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_origin_regex=r"^(https?://(localhost|127\.0\.0\.1)(:\d+)?|https:\/\/([a-zA-Z0-9_-]+\.)*vercel\.app)$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*", "X-Accel-Buffering", "Content-Type"],
)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())[:8]
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Response-Time-Ms"] = str(duration_ms)
    logger.info("%s %s -> %s (%.2fms) [%s]", request.method, request.url.path, response.status_code, duration_ms, request_id)
    return response


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=jsonable_encoder({
            "detail": "Request validation failed.",
            "errors": exc.errors(),
            "path": request.url.path,
        }),
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "Internal server error.",
            "path": request.url.path,
        },
    )

# List of all modular routers
all_routers = [
    auth.router,
    dashboard.router,
    students.router,
    subjects.router,
    study_plans.router,
    tasks.router,
    analytics.router,
    notifications.router,
    ai_tutor.router,
    documents.router,
    notes.router,
    questions.router,
    problems.router,
    feedback.router,
    flashcards.router,
    mindmaps.router,
    *learning_brain_routers,
    academic_intelligence.router,
    examination.router,
    knowledge_base.router,
    *career_routers,
    *v1_foundation_routers,
    questions.quizzes_router,
]

# Register API v1 Routers (/api/v1/...)
for r in all_routers:
    app.include_router(r, prefix=settings.API_V1_STR)

# Register Backwards-Compatible Routers (/api/...)
for r in all_routers:
    app.include_router(r, prefix="/api")

# Compatibility Route: /api/profile/dashboard
app.include_router(dashboard.router, prefix="/api/profile")
app.include_router(dashboard.router, prefix=f"{settings.API_V1_STR}/profile")


@app.get("/")
def root():
    return {
        "platform": settings.PROJECT_NAME,
        "version": "2.0.0",
        "status": "online",
        "documentation": {
            "swagger": "/docs",
            "redoc": "/redoc",
            "openapi": "/openapi.json"
        },
        "engine": "FastAPI + Python 3.11 + SQLAlchemy + PostgreSQL/SQLite"
    }


def _check_database() -> bool:
    db = None
    try:
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
    finally:
        if db is not None:
            try:
                db.close()
            except Exception:
                pass


@app.get("/health")
@app.get("/api/health")
@app.get("/api/v1/health")
def health_check():
    db_ok = _check_database()
    return {
        "status": "healthy" if db_ok else "degraded",
        "database": "connected" if db_ok else "error",
        "environment": settings.ENVIRONMENT,
        "version": "2.0.0"
    }


@app.get("/ready")
@app.get("/api/v1/ready")
def readiness_check():
    from app.services.ai.provider_registry import provider_registry

    db_ok = _check_database()
    active = provider_registry.get_active_provider()
    return {
        "ready": db_ok,
        "database": "connected" if db_ok else "error",
        "ai_provider": active.id if active else None,
        "ai_model": active.default_model() if active else None,
    }
