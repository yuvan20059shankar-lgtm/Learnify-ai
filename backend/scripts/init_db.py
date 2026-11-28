"""
Database Initialization & Non-Secret AI Provider Metadata Seeder.
Run: python scripts/init_db.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.core.database import Base, SessionLocal, engine, ensure_pgvector_extension
import app.models  # noqa: F401
from app.models.ai_provider_setting import AIProviderSetting

DEFAULT_PROVIDER_METADATA = [
    {"provider_id": "openai", "display_name": "OpenAI", "default_model": "gpt-4o-mini", "priority": 1, "supports_vision": True, "is_local": False},
    {"provider_id": "gemini", "display_name": "Google Gemini", "default_model": "gemini-2.0-flash", "priority": 2, "supports_vision": True, "is_local": False},
    {"provider_id": "anthropic", "display_name": "Anthropic Claude", "default_model": "claude-3-5-sonnet-latest", "priority": 3, "supports_vision": True, "is_local": False},
    {"provider_id": "groq", "display_name": "Groq", "default_model": "llama-3.3-70b-versatile", "priority": 4, "supports_vision": False, "is_local": False},
    {"provider_id": "openrouter", "display_name": "OpenRouter", "default_model": "openai/gpt-4o-mini", "priority": 5, "supports_vision": True, "is_local": False},
    {"provider_id": "ollama", "display_name": "Ollama (Local)", "default_model": "llama3.2", "priority": 6, "supports_vision": True, "is_local": True, "base_url": "http://localhost:11434"},
]


def init_db() -> None:
    pgvector_enabled = ensure_pgvector_extension()
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        for meta in DEFAULT_PROVIDER_METADATA:
            exists = db.query(AIProviderSetting).filter(AIProviderSetting.provider_id == meta["provider_id"]).first()
            if not exists:
                db.add(AIProviderSetting(**meta))
        db.commit()
    finally:
        db.close()
    print(f"Database initialized. pgvector_enabled={pgvector_enabled}")


if __name__ == "__main__":
    init_db()
