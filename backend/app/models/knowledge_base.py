"""
Learnify AI - Educational Knowledge Base & Evaluation Models
Supports approved multi-level educational materials, chunked vector retrieval, and measurable evaluations.
"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.core.database import Base

KNOWLEDGE_CATEGORIES = [
    "Primary education",
    "Middle school",
    "Secondary education",
    "Higher secondary",
    "Competitive examinations",
    "Diploma education",
    "Undergraduate education",
    "Postgraduate education",
    "Professional learning",
    "Independent learning",
]


def _gen_uuid():
    return str(uuid.uuid4())


def _utc_now():
    return datetime.now(timezone.utc)


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    title = Column(String(255), nullable=False)
    filename = Column(String(255), nullable=False)
    file_type = Column(String(30), nullable=False)
    file_size = Column(Integer, default=0)
    file_path = Column(String(500), nullable=False)

    education_level = Column(String(80), nullable=False, default="Secondary education", index=True)
    subject = Column(String(120), nullable=False, default="General", index=True)
    topic = Column(String(150), nullable=True)
    chapter = Column(String(150), nullable=True, index=True)
    difficulty_level = Column(String(40), nullable=False, default="Intermediate", index=True)
    source = Column(String(255), nullable=True)
    file_hash = Column(String(64), nullable=True, index=True)

    # Admin verification gate: unapproved documents are NEVER treated as verified knowledge
    is_approved = Column(Boolean, default=False, nullable=False, index=True)
    indexing_status = Column(String(30), default="uploaded", nullable=False, index=True)  # uploaded, processing, indexed, failed
    error_message = Column(Text, nullable=True)
    total_pages = Column(Integer, default=1)
    chunk_count = Column(Integer, default=0)

    uploaded_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    approved_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utc_now)
    updated_at = Column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)

    chunks = relationship(
        "KnowledgeChunk",
        back_populates="document",
        cascade="all, delete-orphan",
        order_by="KnowledgeChunk.chunk_index.asc()",
    )


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    document_id = Column(String(36), ForeignKey("knowledge_documents.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False)
    page_number = Column(Integer, default=1)
    content = Column(Text, nullable=False)
    embedding_json = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utc_now)

    document = relationship("KnowledgeDocument", back_populates="chunks")


class EvaluationResult(Base):
    __tablename__ = "knowledge_evaluation_results"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    dataset_size = Column(Integer, default=0)
    retrieval_accuracy = Column(Float, default=0.0)
    citation_accuracy = Column(Float, default=0.0)
    relevance_score = Column(Float, default=0.0)
    avg_latency_ms = Column(Float, default=0.0)
    provider_used = Column(String(80), nullable=True)
    details_json = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utc_now)
