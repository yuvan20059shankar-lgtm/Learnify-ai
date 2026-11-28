"""
Learnify AI 2.0 - Phase 4 AI Tutor, Documents, Notes, Questions, Flashcards & MindMaps Schemas
"""
from typing import List, Optional, Any, Dict, Literal
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


# ---------------- AI Tutor & Chat ----------------
class AIChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=20000)
    conversation_id: Optional[str] = None
    mode: str = Field(default="Universal Chat")
    subject_id: Optional[str] = None
    topic: Optional[str] = None
    image_url: Optional[str] = None
    attachment_ids: List[str] = []
    use_web_search: bool = False
    use_memory: bool = True
    edit_message_id: Optional[str] = None
    provider: Optional[str] = None
    model: Optional[str] = None
    response_mode: Literal["fast", "balanced", "detailed"] = "balanced"


class AIConversationCreate(BaseModel):
    title: str = Field(default="New Chat", max_length=200)
    mode: str = Field(default="Universal Chat")
    subject_id: Optional[str] = None


class AIConversationUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    is_saved: Optional[bool] = None
    mode: Optional[str] = None


class AIMessageFeedbackRequest(BaseModel):
    rating: int = Field(default=1, ge=-1, le=5)
    feedback_type: str = Field(default="helpful")  # helpful, not_helpful, too_difficult, too_simple, incorrect
    comment: Optional[str] = None


class AIUserPreferencesUpdate(BaseModel):
    preferred_length: Optional[str] = None
    explanation_difficulty: Optional[str] = None
    preferred_language: Optional[str] = None
    learning_style: Optional[str] = None
    response_tone: Optional[str] = None


class WebSearchRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=500)
    max_results: int = Field(default=4, ge=1, le=8)


class AIMessageOut(BaseModel):
    id: str
    role: str
    content: str
    mode: Optional[str] = None
    image_url: Optional[str] = None
    follow_up_suggestions: Optional[List[str]] = None
    token_count: int = 0
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AIConversationOut(BaseModel):
    id: str
    user_id: str
    subject_id: Optional[str] = None
    title: str
    mode: str
    topic: Optional[str] = None
    teach_me_step: int
    teach_me_mastery: float
    created_at: datetime
    updated_at: datetime
    messages: Optional[List[AIMessageOut]] = None

    model_config = ConfigDict(from_attributes=True)


class AIChatResponse(BaseModel):
    conversation_id: str
    message_id: str
    role: str = "assistant"
    content: str
    mode: str
    follow_up_suggestions: List[str]
    is_dev_mode: bool = False
    created_at: datetime


# ---------------- Interactive Teach Me Mode ----------------
class TeachMeStepRequest(BaseModel):
    subject: str = Field(..., min_length=2)
    topic: str = Field(..., min_length=2)
    current_step: int = Field(default=0, ge=0, le=8)
    student_response: Optional[str] = None
    conversation_id: Optional[str] = None


class TeachMeStepResponse(BaseModel):
    conversation_id: Optional[str] = None
    current_step: int
    next_step: int
    stage_name: str
    content: str
    score: float
    passed: bool
    can_advance: bool
    feedback: Optional[str] = None


# ---------------- Document Assistant & RAG ----------------
class DocumentOut(BaseModel):
    id: str
    user_id: str
    subject_id: Optional[str] = None
    filename: str
    file_type: str
    file_size: int
    total_pages: int
    status: str
    summary: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DocumentChatRequest(BaseModel):
    document_id: str
    query: str = Field(..., min_length=1)


class DocumentChatResponse(BaseModel):
    document_id: str
    query: str
    answer: str
    pages_cited: List[int]
    is_grounded: bool
    is_dev_mode: bool = False


# ---------------- Notes Generator ----------------
class NoteGenerateRequest(BaseModel):
    subject: str = "General Studies"
    topic: str = ""
    question: Optional[str] = None
    style: str = "Detailed study notes"
    difficulty: str = "Medium"
    education_level: Optional[str] = None
    unit: Optional[str] = None
    subject_id: Optional[str] = None
    document_id: Optional[str] = None
    conversation_id: Optional[str] = None
    allow_conversation_source: bool = False


class NoteImproveRequest(BaseModel):
    action: str  # simplify, expand, add_examples, explain_terms, summarize, highlight, to_table, revision_material


class NoteUpdateRequest(BaseModel):
    title: Optional[str] = None
    content_markdown: Optional[str] = None
    is_pinned: Optional[bool] = None
    tags: Optional[str] = None


class GeneratedNoteOut(BaseModel):
    id: str
    user_id: str
    subject_id: Optional[str] = None
    title: str
    style: str
    unit: Optional[str] = None
    topic: Optional[str] = None
    difficulty: str
    content_markdown: str
    is_pinned: bool
    tags: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------- Question Generator ----------------
class QuestionGenerateRequest(BaseModel):
    subject: str = "General Studies"
    topic: str = ""
    chapter: Optional[str] = None
    question_type: str = "MCQ"
    difficulty: str = "Intermediate"
    education_level: Optional[str] = None
    count: int = Field(default=4, ge=1, le=20)
    subject_id: Optional[str] = None
    document_id: Optional[str] = None
    note_id: Optional[str] = None


class GeneratedQuestionOut(BaseModel):
    id: str
    user_id: str
    subject_id: Optional[str] = None
    document_id: Optional[str] = None
    question_type: str
    difficulty: str
    question_text: str
    options: List[str] = []
    correct_answer: str
    explanation: str
    topic: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------- Flashcards ----------------
class FlashcardGenerateRequest(BaseModel):
    subject: str
    topic: str
    count: int = Field(default=5, ge=1, le=25)
    subject_id: Optional[str] = None
    collection_title: Optional[str] = None


class FlashcardReviewRequest(BaseModel):
    rating: int = Field(..., ge=1, le=5)  # 1: Again, 2: Hard, 3: Good, 4: Easy, 5: Mastered


class FlashcardOut(BaseModel):
    id: str
    collection_id: str
    user_id: str
    question: str
    answer: str
    difficulty: str
    box: int
    repetitions: int
    last_reviewed: Optional[datetime] = None
    next_review: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class FlashcardCollectionOut(BaseModel):
    id: str
    user_id: str
    subject_id: Optional[str] = None
    title: str
    description: Optional[str] = None
    created_at: datetime
    cards: List[FlashcardOut] = []

    model_config = ConfigDict(from_attributes=True)


# ---------------- Mind Maps ----------------
class MindMapGenerateRequest(BaseModel):
    subject: str
    topic: str
    subject_id: Optional[str] = None


class MindMapOut(BaseModel):
    id: str
    user_id: str
    subject_id: Optional[str] = None
    title: str
    central_concept: str
    nodes: Dict[str, Any]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------- Voice Tutor ----------------
class VoiceSynthesizeRequest(BaseModel):
    text: str = Field(..., max_length=5000)
    voice: Optional[str] = "alloy"


class VoiceSynthesizeResponse(BaseModel):
    text: str
    audio_format: str = "browser_speech_synthesis"
    phonetic_preview: str
