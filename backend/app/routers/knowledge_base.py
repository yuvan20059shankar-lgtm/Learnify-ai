"""
Learnify AI - Educational Knowledge Base, Continuous Improvement, Feedback & Evaluation Router
"""
import hashlib
import json
import os
import uuid
from typing import Optional
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.ai_learning import AIMessage, AIMessageFeedback, AIUsageLog
from app.models.knowledge_base import KNOWLEDGE_CATEGORIES, EvaluationResult, KnowledgeDocument
from app.models.user import User
from app.routers.auth import get_current_user
from app.services.document_service import UPLOAD_DIR
from app.services.knowledge_rag_service import (
    ingest_knowledge_document,
    retrieve_approved_knowledge,
    run_knowledge_evaluation,
)

router = APIRouter(prefix="/knowledge", tags=["Educational Knowledge Base"])

ALLOWED_KB_EXTS = {".pdf", ".docx", ".doc", ".pptx", ".ppt", ".txt", ".md"}
MAX_KB_BYTES = 25 * 1024 * 1024


def _require_admin(user: User) -> None:
    if (user.role or "").lower() != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrator access required.")


def _serialize_doc(doc: KnowledgeDocument) -> dict:
    return {
        "id": doc.id,
        "title": doc.title,
        "filename": doc.filename,
        "file_type": doc.file_type,
        "file_size": doc.file_size,
        "education_level": doc.education_level,
        "subject": doc.subject,
        "topic": doc.topic,
        "chapter": doc.chapter,
        "difficulty_level": doc.difficulty_level,
        "source": doc.source,
        "file_hash": doc.file_hash,
        "is_approved": bool(doc.is_approved),
        "indexing_status": doc.indexing_status,
        "error_message": doc.error_message,
        "total_pages": doc.total_pages,
        "chunk_count": doc.chunk_count,
        "created_at": doc.created_at,
        "updated_at": doc.updated_at,
    }


class KnowledgeMetadataUpdate(BaseModel):
    title: Optional[str] = None
    education_level: Optional[str] = None
    subject: Optional[str] = None
    topic: Optional[str] = None
    chapter: Optional[str] = None
    difficulty_level: Optional[str] = None
    source: Optional[str] = None


class ApprovalRequest(BaseModel):
    is_approved: bool


class FeedbackReviewRequest(BaseModel):
    reviewed: bool = True
    reviewer_notes: Optional[str] = None


class EvaluateRequest(BaseModel):
    run_llm: bool = False


@router.get("/categories")
def list_knowledge_categories():
    """Return all 10 supported educational knowledge categories."""
    return {"categories": KNOWLEDGE_CATEGORIES}


@router.get("/search")
def search_approved_knowledge(
    query: str,
    education_level: Optional[str] = None,
    subject: Optional[str] = None,
    chapter: Optional[str] = None,
    difficulty_level: Optional[str] = None,
    top_k: int = 4,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Semantic search across APPROVED & INDEXED educational knowledge sources only."""
    results = retrieve_approved_knowledge(
        db=db,
        query=query,
        education_level=education_level,
        subject=subject,
        chapter=chapter,
        difficulty_level=difficulty_level,
        top_k=min(max(1, top_k), 10),
    )
    return {"query": query, "results": results, "count": len(results)}


@router.get("/documents")
def list_knowledge_documents(
    education_level: Optional[str] = None,
    approved_only: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List educational knowledge documents (admin sees all; students see approved only)."""
    q = db.query(KnowledgeDocument)
    if (current_user.role or "").lower() != "admin" or approved_only:
        q = q.filter(KnowledgeDocument.is_approved.is_(True))
    if education_level:
        q = q.filter(KnowledgeDocument.education_level == education_level)
    docs = q.order_by(KnowledgeDocument.created_at.desc()).all()
    return [_serialize_doc(d) for d in docs]


@router.post("/documents/upload", status_code=status.HTTP_201_CREATED)
async def upload_knowledge_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str = Form(...),
    education_level: str = Form("Secondary education"),
    subject: str = Form("General"),
    topic: Optional[str] = Form(None),
    chapter: Optional[str] = Form(None),
    difficulty_level: str = Form("Intermediate"),
    source: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Admin-only: Upload educational material & queue background RAG indexing (prevents duplicates)."""
    _require_admin(current_user)

    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_KB_EXTS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type '{ext}'. Allowed: {sorted(ALLOWED_KB_EXTS)}")

    content = await file.read()
    if len(content) > MAX_KB_BYTES:
        raise HTTPException(status_code=400, detail="File exceeds 25 MB limit.")

    content_hash = hashlib.sha256(content).hexdigest()
    existing = db.query(KnowledgeDocument).filter(KnowledgeDocument.file_hash == content_hash).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Duplicate document detected: '{existing.title}' is already in the knowledge base.",
        )

    kb_dir = os.path.join(UPLOAD_DIR, "knowledge_base")
    os.makedirs(kb_dir, exist_ok=True)
    safe_name = f"{uuid.uuid4().hex}_{os.path.basename(file.filename or 'doc' + ext)}"
    dest_path = os.path.join(kb_dir, safe_name)
    with open(dest_path, "wb") as f:
        f.write(content)

    level = education_level if education_level in KNOWLEDGE_CATEGORIES else "Secondary education"
    doc = KnowledgeDocument(
        title=title.strip(),
        filename=file.filename or safe_name,
        file_type=ext.lstrip("."),
        file_size=len(content),
        file_path=dest_path,
        education_level=level,
        subject=subject.strip() or "General",
        topic=topic.strip() if topic else None,
        chapter=chapter.strip() if chapter else None,
        difficulty_level=difficulty_level.strip() or "Intermediate",
        source=source.strip() if source else file.filename,
        file_hash=content_hash,
        is_approved=False,
        indexing_status="processing",
        uploaded_by=current_user.id,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    background_tasks.add_task(ingest_knowledge_document, doc.id)
    return _serialize_doc(doc)


@router.patch("/documents/{doc_id}")
def update_knowledge_document_metadata(
    doc_id: str,
    data: KnowledgeMetadataUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Admin-only: Update educational document metadata (education_level, subject, topic, chapter, difficulty)."""
    _require_admin(current_user)
    doc = db.query(KnowledgeDocument).filter(KnowledgeDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Knowledge document not found.")

    if data.title is not None:
        doc.title = data.title.strip()
    if data.education_level is not None and data.education_level in KNOWLEDGE_CATEGORIES:
        doc.education_level = data.education_level
    if data.subject is not None:
        doc.subject = data.subject.strip()
    if data.topic is not None:
        doc.topic = data.topic.strip()
    if data.chapter is not None:
        doc.chapter = data.chapter.strip()
    if data.difficulty_level is not None:
        doc.difficulty_level = data.difficulty_level.strip()
    if data.source is not None:
        doc.source = data.source.strip()

    db.commit()
    db.refresh(doc)
    return _serialize_doc(doc)


@router.post("/documents/{doc_id}/approve")
def approve_knowledge_document(
    doc_id: str,
    data: ApprovalRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Admin-only: Approve or unapprove a knowledge document for student RAG retrieval."""
    _require_admin(current_user)
    doc = db.query(KnowledgeDocument).filter(KnowledgeDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Knowledge document not found.")
    doc.is_approved = data.is_approved
    doc.approved_by = current_user.id if data.is_approved else None
    db.commit()
    db.refresh(doc)
    return _serialize_doc(doc)


@router.post("/documents/{doc_id}/reprocess")
def reprocess_knowledge_document(
    doc_id: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Admin-only: Re-run extraction, chunking, and embedding generation."""
    _require_admin(current_user)
    doc = db.query(KnowledgeDocument).filter(KnowledgeDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Knowledge document not found.")
    doc.indexing_status = "processing"
    doc.error_message = None
    db.commit()
    background_tasks.add_task(ingest_knowledge_document, doc.id)
    return _serialize_doc(doc)


@router.delete("/documents/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_knowledge_document(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Admin-only: Remove outdated knowledge document and its chunks."""
    _require_admin(current_user)
    doc = db.query(KnowledgeDocument).filter(KnowledgeDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Knowledge document not found.")
    if doc.file_path and os.path.exists(doc.file_path):
        try:
            os.remove(doc.file_path)
        except OSError:
            pass
    db.delete(doc)
    db.commit()
    return None


@router.get("/feedback")
def list_student_feedback(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Admin-only: View student feedback & quality breakdown (never auto-trains on unreviewed data)."""
    _require_admin(current_user)
    rows = db.query(AIMessageFeedback).order_by(AIMessageFeedback.created_at.desc()).limit(100).all()
    counts = dict(
        db.query(AIMessageFeedback.feedback_type, func.count(AIMessageFeedback.id))
        .group_by(AIMessageFeedback.feedback_type)
        .all()
    )
    items = []
    for fb in rows:
        msg = db.query(AIMessage).filter(AIMessage.id == fb.message_id).first()
        items.append({
            "id": fb.id,
            "message_id": fb.message_id,
            "feedback_type": fb.feedback_type,
            "rating": fb.rating,
            "comment": fb.comment,
            "reviewed": bool(fb.reviewed),
            "reviewer_notes": fb.reviewer_notes,
            "message_excerpt": (msg.content[:180] if msg and msg.content else ""),
            "created_at": fb.created_at,
        })
    return {"summary": counts, "items": items}


@router.post("/feedback/{feedback_id}/review")
def review_student_feedback(
    feedback_id: str,
    data: FeedbackReviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Admin-only: Mark feedback as reviewed and attach reviewer notes."""
    _require_admin(current_user)
    fb = db.query(AIMessageFeedback).filter(AIMessageFeedback.id == feedback_id).first()
    if not fb:
        raise HTTPException(status_code=404, detail="Feedback entry not found.")
    fb.reviewed = data.reviewed
    fb.reviewer_notes = data.reviewer_notes
    db.commit()
    db.refresh(fb)
    return {"id": fb.id, "reviewed": fb.reviewed, "reviewer_notes": fb.reviewer_notes}


@router.post("/evaluate")
def trigger_evaluation(
    data: EvaluateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Admin-only: Run real measurable evaluation against the multi-level question dataset."""
    _require_admin(current_user)
    res = run_knowledge_evaluation(db, run_llm=data.run_llm)
    return {
        "id": res.id,
        "dataset_size": res.dataset_size,
        "retrieval_accuracy": res.retrieval_accuracy,
        "citation_accuracy": res.citation_accuracy,
        "relevance_score": res.relevance_score,
        "avg_latency_ms": res.avg_latency_ms,
        "provider_used": res.provider_used,
        "details": json.loads(res.details_json or "[]"),
        "created_at": res.created_at,
    }


@router.get("/dashboard")
def get_admin_knowledge_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Admin-only: Unified Knowledge, Provider, Usage, Feedback & Quality Dashboard."""
    _require_admin(current_user)
    from app.services.ai.provider_registry import provider_registry

    docs = db.query(KnowledgeDocument).order_by(KnowledgeDocument.created_at.desc()).all()
    indexed_count = sum(1 for d in docs if d.indexing_status == "indexed")
    failed_count = sum(1 for d in docs if d.indexing_status == "failed")
    approved_count = sum(1 for d in docs if d.is_approved)

    cat_counts = {}
    for d in docs:
        cat_counts[d.education_level] = cat_counts.get(d.education_level, 0) + 1

    fb_counts = dict(
        db.query(AIMessageFeedback.feedback_type, func.count(AIMessageFeedback.id))
        .group_by(AIMessageFeedback.feedback_type)
        .all()
    )
    total_fb = sum(fb_counts.values())
    helpful_fb = fb_counts.get("helpful", 0)
    quality_rate = round((helpful_fb / total_fb) * 100.0, 1) if total_fb else None

    total_usage = db.query(
        func.count(AIUsageLog.id),
        func.coalesce(func.sum(AIUsageLog.total_tokens), 0),
    ).first()

    evals = (
        db.query(EvaluationResult)
        .order_by(EvaluationResult.created_at.desc())
        .limit(5)
        .all()
    )

    active = provider_registry.get_active_provider()
    return {
        "documents": {
            "total": len(docs),
            "indexed": indexed_count,
            "failed": failed_count,
            "approved": approved_count,
            "items": [_serialize_doc(d) for d in docs],
        },
        "categories": KNOWLEDGE_CATEGORIES,
        "category_counts": cat_counts,
        "ai_status": {
            "active_provider": active.id if active else None,
            "active_model": active.default_model() if active else None,
            "providers": provider_registry.list_statuses(),
        },
        "usage": {
            "total_requests": int(total_usage[0] or 0) if total_usage else 0,
            "total_tokens": int(total_usage[1] or 0) if total_usage else 0,
        },
        "feedback": {
            "total": total_fb,
            "helpful_rate_percent": quality_rate,
            "by_type": fb_counts,
        },
        "evaluations": [
            {
                "id": e.id,
                "dataset_size": e.dataset_size,
                "retrieval_accuracy": e.retrieval_accuracy,
                "citation_accuracy": e.citation_accuracy,
                "relevance_score": e.relevance_score,
                "avg_latency_ms": e.avg_latency_ms,
                "provider_used": e.provider_used,
                "created_at": e.created_at,
            }
            for e in evals
        ],
    }
