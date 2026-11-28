"""
Learnify AI 2.0 - AI Problem Solver Router
Supports text, math, programming code, image/PDF upload with OCR, step-by-step solutions,
follow-up conversations, solution history, and saved solutions in SQLite/PostgreSQL.
"""
import json
import os
import uuid
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.ai_learning import (
    AIMessageAttachment,
    Document,
    DocumentChunk,
    GeneratedNote,
    SolvedProblem,
)
from app.models.user import User
from app.routers.auth import get_current_user
from app.services.document_service import UPLOAD_DIR, extract_document_pages
from app.services.problem_solver_service import (
    extract_ocr_text,
    follow_up_problem,
    solve_academic_problem,
)

router = APIRouter(prefix="/problems", tags=["AI Problem Solver"])

ALLOWED_UPLOAD_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".pdf", ".txt", ".md", ".docx"}
MAX_UPLOAD_BYTES = 15 * 1024 * 1024


class ProblemSolvePayload(BaseModel):
    problem: str = Field(..., min_length=1, max_length=20000)
    subject: str = "Mathematics"
    topic: Optional[str] = None
    input_type: str = "text"  # text, math, code, image, pdf
    programming_language: Optional[str] = None
    education_level: Optional[str] = None
    code_snippet: Optional[str] = None
    attachment_ids: List[str] = []
    document_id: Optional[str] = None
    follow_up_instruction: Optional[str] = None


class ProblemFollowUpPayload(BaseModel):
    problem_id: str
    question: str = ""
    action: str = "custom"  # custom, simpler, alternative, similar, why_step


class ProblemSavePayload(BaseModel):
    problem_id: str
    is_saved: bool = True
    save_as_note: bool = False


def _serialize_problem(row: SolvedProblem) -> dict:
    try:
        verification = json.loads(row.verification_json) if row.verification_json else {}
    except Exception:
        verification = {}
    try:
        follow_ups = json.loads(row.follow_ups_json) if row.follow_ups_json else []
    except Exception:
        follow_ups = []
    return {
        "id": row.id,
        "problem_id": row.id,
        "subject": row.subject,
        "topic": row.topic,
        "input_type": row.input_type,
        "programming_language": row.programming_language,
        "education_level": row.education_level,
        "problem_text": row.problem_text,
        "code_snippet": row.code_snippet,
        "solution": row.solution_markdown,
        "verification": verification,
        "follow_ups": follow_ups,
        "is_saved": row.is_saved,
        "created_at": row.created_at,
    }


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_problem_file(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload an image or PDF/document for problem solving, extracting OCR or document text."""
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_UPLOAD_EXTS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: PNG, JPG, WEBP, PDF, DOCX, TXT.",
        )

    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="File exceeds 15 MB limit.")

    user_dir = os.path.join(UPLOAD_DIR, "problem_solver", current_user.id)
    os.makedirs(user_dir, exist_ok=True)
    safe_name = os.path.basename(file.filename or f"problem{ext}")
    file_path = os.path.join(user_dir, f"{uuid.uuid4().hex[:8]}_{safe_name}")
    with open(file_path, "wb") as buf:
        buf.write(raw)

    is_image = ext in {".png", ".jpg", ".jpeg", ".webp"}
    extracted_text: Optional[str] = None
    if ext == ".docx":
        try:
            pages = extract_document_pages(file_path, ext)
            extracted_text = "\n\n".join(p["text"] for p in pages if p.get("text"))[:8000] or None
        except Exception:
            extracted_text = None
    elif ext in {".txt", ".md"}:
        extracted_text = raw.decode("utf-8", errors="ignore")[:8000] or None
    else:
        extracted_text = extract_ocr_text(file_path, ext)

    att = AIMessageAttachment(
        user_id=current_user.id,
        filename=safe_name,
        file_type=ext.lstrip("."),
        file_size=len(raw),
        file_path=file_path,
        is_image=is_image,
        extracted_text=extracted_text,
    )
    db.add(att)
    db.commit()
    db.refresh(att)

    return {
        "id": att.id,
        "attachment_id": att.id,
        "filename": att.filename,
        "file_type": att.file_type,
        "is_image": att.is_image,
        "extracted_text": att.extracted_text,
        "ocr_used": bool(att.extracted_text),
    }


@router.post("/solve")
def solve_problem(
    data: ProblemSolvePayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Solve a problem step-by-step and persist it in history."""
    if not data.problem.strip():
        raise HTTPException(status_code=422, detail="Problem description cannot be empty.")

    edu_lvl = data.education_level or (
        getattr(current_user.profile, "education_category", "High School") if current_user.profile else "High School"
    )

    image_paths = []
    doc_excerpts = []
    if data.attachment_ids:
        atts = db.query(AIMessageAttachment).filter(
            AIMessageAttachment.id.in_(data.attachment_ids),
            AIMessageAttachment.user_id == current_user.id,
        ).all()
        for a in atts:
            if a.is_image:
                image_paths.append((a.file_path, a.file_type))
            if a.extracted_text:
                doc_excerpts.append(f"[{a.filename}]: {a.extracted_text[:3000]}")

    if data.document_id:
        doc = db.query(Document).filter(Document.id == data.document_id, Document.user_id == current_user.id).first()
        if doc:
            chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).limit(4).all()
            if chunks:
                doc_excerpts.append("\n".join(f"(Page {c.page_number}) {c.content}" for c in chunks))

    res = solve_academic_problem(
        problem=data.problem.strip(),
        subject=data.subject,
        education_level=edu_lvl,
        code_snippet=data.code_snippet,
        document_context="\n\n".join(doc_excerpts) if doc_excerpts else None,
        image_paths=image_paths,
        follow_up_instruction=data.follow_up_instruction,
        programming_language=data.programming_language,
        topic=data.topic,
    )
    if res.get("is_error"):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=res.get("content", "AI provider unavailable."),
        )

    record = SolvedProblem(
        user_id=current_user.id,
        subject=data.subject,
        topic=data.topic,
        input_type=data.input_type,
        programming_language=data.programming_language,
        education_level=edu_lvl,
        problem_text=data.problem.strip(),
        code_snippet=data.code_snippet,
        solution_markdown=res["content"],
        verification_json=json.dumps(res.get("verification") or {}),
        follow_ups_json="[]",
        is_saved=False,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return {
        **_serialize_problem(record),
        "status": res.get("status", "success"),
        "provider": res.get("provider"),
        "model_used": res.get("model_used"),
    }


@router.post("/follow-up")
def follow_up_on_problem(
    data: ProblemFollowUpPayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Ask a follow-up question, request simpler/alternative solutions, or generate a similar problem."""
    row = db.query(SolvedProblem).filter(
        SolvedProblem.id == data.problem_id,
        SolvedProblem.user_id == current_user.id,
    ).first()
    if not row:
        raise HTTPException(status_code=404, detail="Solved problem not found.")

    if data.action == "custom" and not data.question.strip():
        raise HTTPException(status_code=422, detail="Follow-up question cannot be empty.")

    try:
        history = json.loads(row.follow_ups_json or "[]")
    except Exception:
        history = []

    res = follow_up_problem(
        problem_text=row.problem_text,
        subject=row.subject,
        solution_markdown=row.solution_markdown,
        follow_up_question=data.question.strip(),
        action=data.action,
        education_level=row.education_level or "High School",
        history=history,
    )
    if res.get("is_error"):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=res.get("content", "AI provider unavailable."),
        )

    user_label = {
        "simpler": "Explain this more simply",
        "alternative": "Show an alternative solution method",
        "similar": "Generate a similar practice problem",
        "why_step": data.question.strip() or "Why was this step used?",
    }.get(data.action, data.question.strip())

    now_iso = datetime.now(timezone.utc).isoformat()
    history.append({"role": "user", "content": user_label, "created_at": now_iso})
    history.append({"role": "assistant", "content": res["content"], "created_at": now_iso})
    row.follow_ups_json = json.dumps(history)
    db.commit()
    db.refresh(row)

    return {
        "problem_id": row.id,
        "answer": res["content"],
        "follow_ups": history,
    }


@router.get("/history")
def get_problem_history(
    q: Optional[str] = Query(None),
    subject: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve recent solved problems with optional search and subject filter."""
    query = db.query(SolvedProblem).filter(SolvedProblem.user_id == current_user.id)
    if subject and subject != "All":
        query = query.filter(SolvedProblem.subject == subject)
    rows = query.order_by(SolvedProblem.created_at.desc()).limit(50).all()
    if q and q.strip():
        needle = q.strip().lower()
        rows = [
            r for r in rows
            if needle in (r.problem_text or "").lower()
            or needle in (r.topic or "").lower()
            or needle in (r.subject or "").lower()
        ]
    return [_serialize_problem(r) for r in rows]


@router.get("/saved")
def get_saved_problems(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve all bookmarked/saved solutions."""
    rows = (
        db.query(SolvedProblem)
        .filter(SolvedProblem.user_id == current_user.id, SolvedProblem.is_saved.is_(True))
        .order_by(SolvedProblem.updated_at.desc())
        .all()
    )
    return [_serialize_problem(r) for r in rows]


@router.post("/save")
def save_problem_solution(
    data: ProblemSavePayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Mark a solved problem as saved (and optionally copy to AI Notes Generator)."""
    row = db.query(SolvedProblem).filter(
        SolvedProblem.id == data.problem_id,
        SolvedProblem.user_id == current_user.id,
    ).first()
    if not row:
        raise HTTPException(status_code=404, detail="Solved problem not found.")

    row.is_saved = data.is_saved
    note_id = None
    if data.save_as_note:
        note = GeneratedNote(
            user_id=current_user.id,
            title=f"{row.subject}: {row.problem_text[:48]}",
            style="Concept explanations",
            topic=row.topic or row.subject,
            difficulty="Medium",
            content_markdown=row.solution_markdown,
            tags=f"problem-solver,{row.subject.lower()}",
        )
        db.add(note)
        db.flush()
        note_id = note.id

    db.commit()
    db.refresh(row)
    return {"status": "saved" if row.is_saved else "unsaved", "problem_id": row.id, "is_saved": row.is_saved, "note_id": note_id}


@router.delete("/{problem_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_problem_history(
    problem_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = db.query(SolvedProblem).filter(
        SolvedProblem.id == problem_id,
        SolvedProblem.user_id == current_user.id,
    ).first()
    if not row:
        raise HTTPException(status_code=404, detail="Solved problem not found.")
    db.delete(row)
    db.commit()
    return None
