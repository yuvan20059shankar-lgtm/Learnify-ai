"""
Database Engine & Session Management (PostgreSQL + pgvector & SQLite dev fallback)
"""
import logging
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker
from app.core.config import settings

logger = logging.getLogger("learnify.db")

# Detect if using SQLite vs PostgreSQL
is_sqlite = settings.DATABASE_URL.startswith("sqlite")

connect_args = {"check_same_thread": False} if is_sqlite else {}
engine_kwargs = {"connect_args": connect_args, "echo": False}
if not is_sqlite:
    engine_kwargs.update({
        "pool_pre_ping": True,
        "pool_size": 10,
        "max_overflow": 20,
    })

engine = create_engine(settings.DATABASE_URL, **engine_kwargs)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def ensure_pgvector_extension() -> bool:
    """Enable pgvector extension on PostgreSQL when available. Returns True if enabled."""
    if is_sqlite:
        return False
    try:
        with engine.begin() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        return True
    except Exception as exc:
        logger.warning("pgvector extension unavailable: %s", exc)
        return False


def check_db_connection() -> dict:
    """Run a live SELECT 1 connectivity probe against the configured database."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"connected": True, "dialect": "sqlite" if is_sqlite else "postgresql"}
    except Exception as exc:
        return {"connected": False, "dialect": "sqlite" if is_sqlite else "postgresql", "error": str(exc)[:120]}


def get_db():
    """Dependency that provides a database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
