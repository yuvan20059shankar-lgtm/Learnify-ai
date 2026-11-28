"""
Learnify AI 2.0 - Phase 4 AI Tutor, Documents, Notes, Questions, Flashcards & MindMaps Models
"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    Text,
    Index
)
from sqlalchemy.orm import relationship
from app.core.database import Base


def _gen_uuid() -> str:
    return str(uuid.uuid4())


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class AIConversation(Base):
    __tablename__ = "ai_conversations"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True)
    title = Column(String(200), nullable=False, default="Academic Tutoring Session")
    mode = Column(String(50), nullable=False, default="Learn Mode")  # Learn, Explain, Practice, Exam, Revision, Interview Prep
    topic = Column(String(200), nullable=True)
    teach_me_step = Column(Integer, default=0)  # 0 to 8 in pedagogical progression
    teach_me_mastery = Column(Float, default=0.0)  # 0.0 to 100.0%
    is_saved = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=_utc_now)
    updated_at = Column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)

    user = relationship("User", backref="ai_conversations")
    subject = relationship("Subject", backref="ai_conversations")
    messages = relationship("AIMessage", back_populates="conversation", cascade="all, delete-orphan", order_by="AIMessage.created_at.asc()")


class AIMessage(Base):
    __tablename__ = "ai_messages"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    conversation_id = Column(String(36), ForeignKey("ai_conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(20), nullable=False)  # "user", "assistant", "system"
    content = Column(Text, nullable=False)
    mode = Column(String(50), nullable=True)
    image_url = Column(String(500), nullable=True)
    follow_up_suggestions = Column(Text, nullable=True)  # JSON array string
    token_count = Column(Integer, default=0)
    prompt_tokens = Column(Integer, default=0)
    completion_tokens = Column(Integer, default=0)
    model_used = Column(String(100), nullable=True)
    is_error = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=_utc_now)

    conversation = relationship("AIConversation", back_populates="messages")
    attachments = relationship("AIMessageAttachment", back_populates="message", cascade="all, delete-orphan")


class AIMessageAttachment(Base):
    __tablename__ = "ai_message_attachments"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    conversation_id = Column(String(36), ForeignKey("ai_conversations.id", ondelete="CASCADE"), nullable=True, index=True)
    message_id = Column(String(36), ForeignKey("ai_messages.id", ondelete="CASCADE"), nullable=True, index=True)

    filename = Column(String(255), nullable=False)
    file_type = Column(String(30), nullable=False)
    file_size = Column(Integer, default=0)
    file_path = Column(String(500), nullable=False)
    is_image = Column(Boolean, default=False)
    extracted_text = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utc_now)

    message = relationship("AIMessage", back_populates="attachments")
    user = relationship("User", backref="ai_attachments")


class AIUserPreferences(Base):
    __tablename__ = "ai_user_preferences"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)

    preferred_length = Column(String(30), default="Balanced")  # Concise, Balanced, Detailed
    explanation_difficulty = Column(String(30), default="Intermediate")  # Beginner, Intermediate, Advanced
    preferred_language = Column(String(50), default="English")
    learning_style = Column(String(50), default="Practical")
    response_tone = Column(String(50), default="Helpful & Clear")
    updated_at = Column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)

    user = relationship("User", backref="ai_preferences")


class AIMessageFeedback(Base):
    __tablename__ = "ai_message_feedbacks"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    message_id = Column(String(36), ForeignKey("ai_messages.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    rating = Column(Integer, default=1)  # 1 (thumbs up) or -1 (thumbs down)
    feedback_type = Column(String(30), default="helpful", nullable=False)  # helpful, not_helpful, too_difficult, too_simple, incorrect
    comment = Column(Text, nullable=True)
    reviewed = Column(Boolean, default=False, nullable=False)
    reviewer_notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utc_now)

    user = relationship("User", backref="ai_feedbacks")


class AIUsageLog(Base):
    __tablename__ = "ai_usage_logs"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    conversation_id = Column(String(36), ForeignKey("ai_conversations.id", ondelete="SET NULL"), nullable=True)
    model_used = Column(String(100), nullable=False)
    prompt_tokens = Column(Integer, default=0)
    completion_tokens = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    status = Column(String(30), default="success")  # success, error, missing_key, rate_limited
    created_at = Column(DateTime(timezone=True), default=_utc_now, index=True)

    user = relationship("User", backref="ai_usage_logs")


class Document(Base):
    __tablename__ = "documents"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True)
    filename = Column(String(255), nullable=False)
    file_type = Column(String(20), nullable=False)  # pdf, pptx, docx, txt
    file_size = Column(Integer, nullable=False, default=0)
    file_path = Column(String(500), nullable=False)
    total_pages = Column(Integer, default=1)
    status = Column(String(50), default="indexed")  # uploaded, processing, indexed, failed
    summary = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utc_now)

    user = relationship("User", backref="documents")
    subject = relationship("Subject", backref="documents")
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan", order_by="DocumentChunk.chunk_index.asc()")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False)
    page_number = Column(Integer, default=1)
    content = Column(Text, nullable=False)
    embedding_json = Column(Text, nullable=True)  # Vector embedding JSON serialized
    created_at = Column(DateTime(timezone=True), default=_utc_now)

    document = relationship("Document", back_populates="chunks")


class GeneratedNote(Base):
    __tablename__ = "generated_notes"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True)
    title = Column(String(255), nullable=False)
    style = Column(String(100), default="Detailed notes")
    unit = Column(String(100), nullable=True)
    topic = Column(String(200), nullable=True)
    difficulty = Column(String(50), default="Medium")
    content_markdown = Column(Text, nullable=False)
    is_pinned = Column(Boolean, default=False)
    tags = Column(String(255), nullable=True)  # Comma-separated or JSON
    created_at = Column(DateTime(timezone=True), default=_utc_now)
    updated_at = Column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)

    user = relationship("User", backref="generated_notes")
    subject = relationship("Subject", backref="generated_notes")


class GeneratedQuestion(Base):
    __tablename__ = "generated_questions"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="SET NULL"), nullable=True, index=True)
    question_type = Column(String(50), nullable=False, default="MCQ")  # MCQ, Fill in the blanks, True/False, Short, Long, Application, Programming
    difficulty = Column(String(50), nullable=False, default="Medium")  # Easy, Medium, Hard, Expert
    question_text = Column(Text, nullable=False)
    options_json = Column(Text, nullable=True)  # JSON list for MCQs
    correct_answer = Column(Text, nullable=False)
    explanation = Column(Text, nullable=False)
    topic = Column(String(200), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utc_now)

    user = relationship("User", backref="generated_questions")
    subject = relationship("Subject", backref="generated_questions")
    document = relationship("Document", backref="generated_questions")


class FlashcardCollection(Base):
    __tablename__ = "flashcard_collections"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(String(500), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utc_now)

    user = relationship("User", backref="flashcard_collections")
    subject = relationship("Subject", backref="flashcard_collections")
    cards = relationship("Flashcard", back_populates="collection", cascade="all, delete-orphan")


class Flashcard(Base):
    __tablename__ = "flashcards"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    collection_id = Column(String(36), ForeignKey("flashcard_collections.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    difficulty = Column(String(50), default="Medium")
    box = Column(Integer, default=1)  # Leitner Box 1-5
    repetitions = Column(Integer, default=0)
    last_reviewed = Column(DateTime(timezone=True), nullable=True)
    next_review = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utc_now)

    collection = relationship("FlashcardCollection", back_populates="cards")
    user = relationship("User", backref="flashcards")


class MindMap(Base):
    __tablename__ = "mind_maps"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True)
    title = Column(String(200), nullable=False)
    central_concept = Column(String(200), nullable=False)
    nodes_json = Column(Text, nullable=False)  # Hierarchical JSON tree of nodes
    created_at = Column(DateTime(timezone=True), default=_utc_now)

    user = relationship("User", backref="mind_maps")
    subject = relationship("Subject", backref="mind_maps")


class SolvedProblem(Base):
    __tablename__ = "solved_problems"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject = Column(String(80), nullable=False, default="Mathematics", index=True)
    topic = Column(String(200), nullable=True)
    input_type = Column(String(40), default="text")  # text, math, code, image, pdf
    programming_language = Column(String(40), nullable=True)
    education_level = Column(String(80), default="High School")
    problem_text = Column(Text, nullable=False)
    code_snippet = Column(Text, nullable=True)
    solution_markdown = Column(Text, nullable=False)
    verification_json = Column(Text, nullable=True)
    follow_ups_json = Column(Text, nullable=True)
    is_saved = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=_utc_now, index=True)
    updated_at = Column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)

    user = relationship("User", backref="solved_problems")


class PlatformFeedback(Base):
    """Student feedback across all 10 core features (ratings, helpfulness, bug/error reports, suggestions)."""
    __tablename__ = "platform_feedbacks"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    feature_key = Column(String(60), nullable=False, index=True)
    rating = Column(Integer, default=5, nullable=False)  # 1-5
    helpful = Column(Boolean, nullable=True)
    feedback_type = Column(String(40), default="helpful", nullable=False, index=True)  # helpful, not_helpful, incorrect, suggestion, technical_issue
    comment = Column(Text, nullable=True)
    is_reviewed = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utc_now, index=True)

    user = relationship("User", backref="platform_feedbacks")
