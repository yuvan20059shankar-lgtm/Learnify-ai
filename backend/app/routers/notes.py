"""
Learnify AI 2.0 - AI Smart Notes Generator Router
Supports Topic, Question, Document (PDF/DOCX/PPTX/TXT), Syllabus, and Conversation sources,
plus AI Note Improvement, Search, PDF Export, and Study Planner Revision Scheduling.
"""
import os
import uuid
from datetime import date, datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import Response
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.academic import Subject
from app.models.ai_learning import AIConversation, AIMessage, Document, DocumentChunk, GeneratedNote
from app.models.study_planner import StudyScheduleItem
from app.models.user import User
from app.routers.auth import get_current_user
from app.schemas.ai_learning import (
    GeneratedNoteOut,
    NoteGenerateRequest,
    NoteImproveRequest,
    NoteUpdateRequest,
)
from app.services.document_service import UPLOAD_DIR, extract_document_pages
from app.services.notes_ai_service import (
    export_note_to_pdf_bytes,
    generate_ai_study_notes,
    improve_ai_study_note,
)

router = APIRouter(prefix="/notes", tags=["AI Smart Notes Generator"])
ALLOWED_NOTE_DOC_EXTS = {".pdf", ".docx", ".doc", ".pptx", ".ppt", ".txt", ".md"}


@router.get("", response_model=List[GeneratedNoteOut])
def get_user_notes(
    subject_id: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List saved study notes with optional subject and search filters."""
    query = db.query(GeneratedNote).filter(GeneratedNote.user_id == current_user.id)
    if subject_id:
        query = query.filter(GeneratedNote.subject_id == subject_id)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                GeneratedNote.title.ilike(pattern),
                GeneratedNote.topic.ilike(pattern),
                GeneratedNote.content_markdown.ilike(pattern),
            )
        )
    return query.order_by(GeneratedNote.is_pinned.desc(), GeneratedNote.updated_at.desc()).all()


@router.post("/generate", response_model=GeneratedNoteOut, status_code=status.HTTP_201_CREATED)
def generate_note(
    data: NoteGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate and persist structured study notes using the real configured AI provider."""
    if not (data.topic or "").strip() and not (data.question or "").strip() and not data.document_id and not data.conversation_id:
        raise HTTPException(status_code=422, detail="Provide a topic, question, document, or conversation.")

    edu_level = data.education_level or (
        getattr(current_user.profile, "education_category", "High School") if current_user.profile else "High School"
    )

    syllabus_ctx = None
    if data.subject_id:
        sub = db.query(Subject).filter(Subject.id == data.subject_id, Subject.user_id == current_user.id).first()
        if sub:
            syllabus_ctx = f"Subject: {sub.name} ({sub.code}). Syllabus/Description: {sub.description or 'N/A'}"

    doc_pages = None
    doc_name = None
    if data.document_id:
        doc = db.query(Document).filter(Document.id == data.document_id, Document.user_id == current_user.id).first()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found.")
        doc_name = doc.filename
        chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).order_by(DocumentChunk.chunk_index.asc()).all()
        doc_pages = [{"page": c.page_number, "text": c.content} for c in chunks]

    conv_excerpt = None
    if data.conversation_id:
        if not data.allow_conversation_source:
            raise HTTPException(status_code=400, detail="Explicit user permission is required to generate notes from a conversation.")
        conv = db.query(AIConversation).filter(AIConversation.id == data.conversation_id, AIConversation.user_id == current_user.id).first()
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found.")
        msgs = db.query(AIMessage).filter(AIMessage.conversation_id == conv.id).order_by(AIMessage.created_at.asc()).all()
        conv_excerpt = "\n".join(f"{m.role.upper()}: {m.content[:600]}" for m in msgs[-10:])

    topic_label = (data.topic or data.question or doc_name or "Study Notes").strip()[:120]
    res = generate_ai_study_notes(
        subject=data.subject,
        topic=topic_label,
        style=data.style,
        difficulty=data.difficulty,
        education_level=edu_level,
        unit=data.unit,
        question=data.question,
        document_pages=doc_pages,
        document_name=doc_name,
        syllabus_context=syllabus_ctx,
        conversation_excerpt=conv_excerpt,
    )
    if res.get("is_error"):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=res.get("content", "AI provider unavailable."))

    note = GeneratedNote(
        user_id=current_user.id,
        subject_id=data.subject_id,
        title=f"{topic_label} ({data.style})",
        style=data.style,
        unit=data.unit,
        topic=topic_label,
        difficulty=data.difficulty,
        content_markdown=res["content"],
        is_pinned=False,
        tags=f"{data.subject.lower()},{topic_label.lower()}",
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


@router.post("/generate-from-file", response_model=GeneratedNoteOut, status_code=status.HTTP_201_CREATED)
async def generate_note_from_file(
    file: UploadFile = File(...),
    subject: str = Form("General Studies"),
    topic: str = Form(""),
    style: str = Form("Detailed study notes"),
    difficulty: str = Form("Medium"),
    education_level: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload PDF, DOCX, PPTX, or TXT and generate source-cited AI study notes."""
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_NOTE_DOC_EXTS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type '{ext}'.")

    content = await file.read()
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    tmp_path = os.path.join(UPLOAD_DIR, f"note_{uuid.uuid4().hex}{ext}")
    with open(tmp_path, "wb") as f:
        f.write(content)

    try:
        pages = extract_document_pages(tmp_path, ext.lstrip("."))
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass

    if not pages:
        raise HTTPException(status_code=400, detail="No readable text extracted from the uploaded file.")

    edu_lvl = education_level or (
        getattr(current_user.profile, "education_category", "High School") if current_user.profile else "High School"
    )
    topic_label = topic.strip() or os.path.splitext(file.filename or "Uploaded Document")[0]

    res = generate_ai_study_notes(
        subject=subject,
        topic=topic_label,
        style=style,
        difficulty=difficulty,
        education_level=edu_lvl,
        document_pages=pages,
        document_name=file.filename,
    )
    if res.get("is_error"):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=res.get("content", "AI provider unavailable."))

    note = GeneratedNote(
        user_id=current_user.id,
        title=f"{topic_label} ({style})",
        style=style,
        topic=topic_label,
        difficulty=difficulty,
        content_markdown=res["content"],
        tags=f"{subject.lower()},document",
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


@router.get("/{note_id}", response_model=GeneratedNoteOut)
def get_note_detail(note_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    note = db.query(GeneratedNote).filter(GeneratedNote.id == note_id, GeneratedNote.user_id == current_user.id).first()
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found or access denied.")
    return note


@router.put("/{note_id}", response_model=GeneratedNoteOut)
def update_note(
    note_id: str,
    data: NoteUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    note = db.query(GeneratedNote).filter(GeneratedNote.id == note_id, GeneratedNote.user_id == current_user.id).first()
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found or access denied.")

    if data.title is not None:
        note.title = data.title.strip()
    if data.content_markdown is not None:
        note.content_markdown = data.content_markdown
    if data.is_pinned is not None:
        note.is_pinned = data.is_pinned
    if data.tags is not None:
        note.tags = data.tags

    note.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(note)
    return note


@router.post("/{note_id}/improve", response_model=GeneratedNoteOut)
def improve_note(
    note_id: str,
    data: NoteImproveRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Apply an AI improvement action (simplify, expand, add_examples, explain_terms, summarize, highlight, to_table, revision_material)."""
    note = db.query(GeneratedNote).filter(GeneratedNote.id == note_id, GeneratedNote.user_id == current_user.id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found.")

    edu_lvl = getattr(current_user.profile, "education_category", "High School") if current_user.profile else "High School"
    try:
        res = improve_ai_study_note(note.content_markdown, data.action, education_level=edu_lvl)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if res.get("is_error"):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=res.get("content", "AI provider unavailable."))

    note.content_markdown = res["content"]
    note.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(note)
    return note


@router.get("/{note_id}/export-pdf")
def export_note_pdf(note_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Export a saved study note as a downloadable PDF."""
    note = db.query(GeneratedNote).filter(GeneratedNote.id == note_id, GeneratedNote.user_id == current_user.id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found.")
    pdf_bytes = export_note_to_pdf_bytes(note.title, note.content_markdown)
    safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in note.title)[:60]
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}.pdf"'},
    )


@router.post("/{note_id}/schedule-revision")
def schedule_note_revision(note_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Turn a saved study note into a scheduled revision session in the AI Study Planner."""
    note = db.query(GeneratedNote).filter(GeneratedNote.id == note_id, GeneratedNote.user_id == current_user.id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found.")

    item = StudyScheduleItem(
        user_id=current_user.id,
        period_type="weekly",
        scheduled_date=date.today().isoformat(),
        subject=(note.tags.split(",")[0] if note.tags else "General Studies").title(),
        topic=f"Revise Note: {note.topic or note.title}",
        learning_objectives=f"Review '{note.title}' and solve self-check questions.",
        duration_minutes=35,
        break_minutes=10,
        priority="High",
        difficulty=note.difficulty,
        recommended_activity="Note Revision & Active Recall",
        is_revision=True,
        status="Pending",
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"status": "scheduled", "schedule_item_id": item.id, "scheduled_date": item.scheduled_date}


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(note_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    note = db.query(GeneratedNote).filter(GeneratedNote.id == note_id, GeneratedNote.user_id == current_user.id).first()
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found or access denied.")
    db.delete(note)
    db.commit()
    return None
