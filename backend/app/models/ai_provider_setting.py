"""
AI Provider Settings Metadata Model (Never stores API keys or secrets).
"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Integer, String
from app.core.database import Base


class AIProviderSetting(Base):
    __tablename__ = "ai_provider_settings"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    provider_id = Column(String(50), unique=True, nullable=False, index=True)  # openai, gemini, anthropic, groq, openrouter, ollama
    display_name = Column(String(100), nullable=False)
    default_model = Column(String(120), nullable=False)
    priority = Column(Integer, default=99, nullable=False)
    is_enabled = Column(Boolean, default=True, nullable=False)
    supports_vision = Column(Boolean, default=False, nullable=False)
    is_local = Column(Boolean, default=False, nullable=False)
    base_url = Column(String(255), nullable=True)

    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
