"""
Learnify AI 2.0 - AI Question Generator & Interactive Quiz Engine Router
Supports all 10 question types, 5 difficulty levels, PDF/DOCX/PPTX/Notes/Syllabus sources,
timed quizzes with hidden answers, intelligent evaluation, and performance history.
"""
import json
import os
import uuid
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.academic import Subject
from app.models.ai_learning import Document, DocumentChunk, GeneratedNote, GeneratedQuestion
from app.models.learning_brain import TopicPerformance
from app.models.quiz import QuizSession
from app.models.user import User
from app.routers.auth import get_current_user
from app.schemas.ai_learning import GeneratedQuestionOut, QuestionGenerateRequest
from app.services.document_service import UPLOAD_DIR, extract_document_pages
from app.services.question_ai_service import (
    SUPPORTED_DIFFICULTIES,
    SUPPORTED_QUESTION_TYPES,
    evaluate_quiz_answers,
    generate_ai_questions,
    improve_ai_question,
)

router = APIRouter(prefix="/questions", tags=["AI Question Generator & Quiz Engine"])
quizzes_router = APIRouter(prefix="/quizzes", tags=["Interactive Quizzes"])
ALLOWED_Q_EXTS = {".pdf", ".docx", ".doc", ".pptx", ".ppt", ".txt", ".md"}


def _format_question(q: GeneratedQuestion) -> dict:
    options = []
    if q.options_json:
        try:
            options = json.loads(q.options_json)
        except Exception:
            options = []
    return {
        "id": q.id,
        "user_id": q.user_id,
        "subject_id": q.subject_id,
        "document_id": q.document_id,
        "question_type": q.question_type,
        "difficulty": q.difficulty,
        "question_text": q.question_text,
        "options": options,
        "correct_answer": q.correct_answer,
        "explanation": q.explanation,
        "topic": q.topic,
        "created_at": q.created_at,
    }


class QuizCreateRequest(BaseModel):
    title: Optional[str] = None
    subject: str = "General Studies"
    topic: str
    chapter: Optional[str] = None
    question_type: str = "MCQ"
    difficulty: str = "Intermediate"
    education_level: Optional[str] = None
    count: int = Field(default=5, ge=1, le=20)
    time_limit_minutes: int = Field(default=15, ge=1, le=180)
    marks_per_question: float = Field(default=1.0, ge=0.5, le=20.0)
    document_id: Optional[str] = None
    note_id: Optional[str] = None
    subject_id: Optional[str] = None


class QuizSubmitRequest(BaseModel):
    answers: Dict[str, str] = {}


class QuestionImproveRequest(BaseModel):
    action: str = "explain"  # explain, step_by_step, similar, harder, easier


def _resolve_adaptive_profile(db: Session, user: User, requested_difficulty: str) -> tuple[str, List[str]]:
    """Resolve Adaptive difficulty and weak topics from student's TopicPerformance & QuizSession history."""
    tps = db.query(TopicPerformance).filter(TopicPerformance.user_id == user.id).all()
    weak_topics = [tp.topic_name for tp in tps if tp.attempts > 0 and tp.accuracy_rate < 65.0]
    if requested_difficulty != "Adaptive":
        return requested_difficulty, weak_topics

    rates = [tp.accuracy_rate for tp in tps if tp.attempts > 0]
    if not rates:
        submitted = (
            db.query(QuizSession)
            .filter(QuizSession.user_id == user.id, QuizSession.status == "submitted")
            .order_by(QuizSession.created_at.desc())
            .limit(5)
            .all()
        )
        rates = [q.accuracy_percent for q in submitted]
    if not rates:
        return "Intermediate", weak_topics
    avg = sum(rates) / len(rates)
    if avg < 55.0:
        return "Easy", weak_topics
    if avg <= 80.0:
        return "Intermediate", weak_topics
    return "Advanced", weak_topics


def _resolve_source_context(db: Session, user: User, subject_id: Optional[str], document_id: Optional[str], note_id: Optional[str]) -> Optional[str]:
    parts: List[str] = []
    if subject_id:
        sub = db.query(Subject).filter(Subject.id == subject_id, Subject.user_id == user.id).first()
        if sub:
            parts.append(f"Syllabus ({sub.name}): {sub.description or ''}")
    if document_id:
        doc = db.query(Document).filter(Document.id == document_id, Document.user_id == user.id).first()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found.")
        chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).order_by(DocumentChunk.chunk_index.asc()).limit(10).all()
        if chunks:
            parts.append("\n".join(f"(Page {c.page_number}) {c.content}" for c in chunks))
    if note_id:
        note = db.query(GeneratedNote).filter(GeneratedNote.id == note_id, GeneratedNote.user_id == user.id).first()
        if not note:
            raise HTTPException(status_code=404, detail="Note not found.")
        parts.append(f"Study Note ({note.title}):\n{note.content_markdown[:4000]}")
    return "\n\n".join(parts) if parts else None


@router.get("/meta")
def get_question_generator_meta():
    return {"question_types": SUPPORTED_QUESTION_TYPES, "difficulties": SUPPORTED_DIFFICULTIES}


@router.get("", response_model=List[GeneratedQuestionOut])
def get_user_questions(
    question_type: Optional[str] = Query(None),
    difficulty: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(GeneratedQuestion).filter(GeneratedQuestion.user_id == current_user.id)
    if question_type:
        query = query.filter(GeneratedQuestion.question_type == question_type)
    if difficulty:
        query = query.filter(GeneratedQuestion.difficulty == difficulty)
    questions = query.order_by(GeneratedQuestion.created_at.desc()).all()
    return [_format_question(q) for q in questions]


@router.post("/generate", response_model=List[GeneratedQuestionOut], status_code=status.HTTP_201_CREATED)
def generate_questions_endpoint(
    data: QuestionGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    edu_lvl = data.education_level or (
        getattr(current_user.profile, "education_category", "High School") if current_user.profile else "High School"
    )
    src_ctx = _resolve_source_context(db, current_user, data.subject_id, data.document_id, data.note_id)
    topic_val = (data.topic or data.chapter or data.subject or "Practice").strip()
    resolved_diff, weak_topics = _resolve_adaptive_profile(db, current_user, data.difficulty)

    res = generate_ai_questions(
        subject=data.subject,
        topic=topic_val,
        question_type=data.question_type,
        difficulty=resolved_diff,
        count=data.count,
        education_level=edu_lvl,
        chapter=data.chapter,
        source_context=src_ctx,
        weak_topics=weak_topics,
    )
    if res.get("is_error"):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=res.get("error", "AI provider unavailable."))

    persisted = []
    for item in res["questions"]:
        q = GeneratedQuestion(
            user_id=current_user.id,
            subject_id=data.subject_id,
            document_id=data.document_id,
            question_type=item["question_type"],
            difficulty=item["difficulty"],
            question_text=item["question_text"],
            options_json=json.dumps(item.get("options", [])),
            correct_answer=item["correct_answer"],
            explanation=item["explanation"],
            topic=item.get("topic", topic_val),
        )
        db.add(q)
        persisted.append(q)

    db.commit()
    for q in persisted:
        db.refresh(q)
    return [_format_question(q) for q in persisted]


@router.post("/generate-from-file", response_model=List[GeneratedQuestionOut], status_code=status.HTTP_201_CREATED)
async def generate_questions_from_file(
    file: UploadFile = File(...),
    subject: str = Form("General Studies"),
    topic: str = Form(""),
    question_type: str = Form("MCQ"),
    difficulty: str = Form("Intermediate"),
    count: int = Form(5),
    education_level: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_Q_EXTS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type '{ext}'.")
    raw = await file.read()
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    tmp_path = os.path.join(UPLOAD_DIR, f"q_{uuid.uuid4().hex}{ext}")
    with open(tmp_path, "wb") as f:
        f.write(raw)
    try:
        pages = extract_document_pages(tmp_path, ext.lstrip("."))
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
    if not pages:
        raise HTTPException(status_code=400, detail="No readable text extracted from file.")

    src_ctx = "\n".join(f"(Page {p['page']}) {p['text'][:1200]}" for p in pages[:6])
    edu_lvl = education_level or (
        getattr(current_user.profile, "education_category", "High School") if current_user.profile else "High School"
    )
    topic_val = topic.strip() or os.path.splitext(file.filename or "Document")[0]

    res = generate_ai_questions(
        subject=subject,
        topic=topic_val,
        question_type=question_type,
        difficulty=difficulty,
        count=min(max(1, count), 20),
        education_level=edu_lvl,
        source_context=src_ctx,
    )
    if res.get("is_error"):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=res.get("error", "AI provider unavailable."))

    persisted = []
    for item in res["questions"]:
        q = GeneratedQuestion(
            user_id=current_user.id,
            question_type=item["question_type"],
            difficulty=item["difficulty"],
            question_text=item["question_text"],
            options_json=json.dumps(item.get("options", [])),
            correct_answer=item["correct_answer"],
            explanation=item["explanation"],
            topic=item.get("topic", topic_val),
        )
        db.add(q)
        persisted.append(q)
    db.commit()
    for q in persisted:
        db.refresh(q)
    return [_format_question(q) for q in persisted]


@router.post("/quizzes/create", status_code=status.HTTP_201_CREATED)
def create_timed_quiz(
    data: QuizCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a timed interactive quiz; hides correct answers & explanations until submission."""
    edu_lvl = data.education_level or (
        getattr(current_user.profile, "education_category", "High School") if current_user.profile else "High School"
    )
    src_ctx = _resolve_source_context(db, current_user, data.subject_id, data.document_id, data.note_id)
    resolved_diff, weak_topics = _resolve_adaptive_profile(db, current_user, data.difficulty)
    res = generate_ai_questions(
        subject=data.subject,
        topic=data.topic,
        question_type=data.question_type,
        difficulty=resolved_diff,
        count=data.count,
        education_level=edu_lvl,
        chapter=data.chapter,
        source_context=src_ctx,
        weak_topics=weak_topics,
    )
    if res.get("is_error"):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=res.get("error", "AI provider unavailable."))

    q_list = []
    for idx, q in enumerate(res["questions"]):
        q_list.append({**q, "id": str(idx + 1)})

    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=data.time_limit_minutes)
    total_marks = round(len(q_list) * data.marks_per_question, 2)

    quiz = QuizSession(
        user_id=current_user.id,
        title=data.title or f"{data.subject}: {data.topic} Quiz",
        subject=data.subject,
        topic=data.topic,
        education_level=edu_lvl,
        question_type=data.question_type,
        difficulty=data.difficulty,
        time_limit_minutes=data.time_limit_minutes,
        marks_per_question=data.marks_per_question,
        total_marks=total_marks,
        instructions=f"Answer all {len(q_list)} {data.question_type} question(s) within {data.time_limit_minutes} minutes. Each question carries {data.marks_per_question} mark(s).",
        questions_json=json.dumps(q_list),
        started_at=now,
        expires_at=expires,
        status="active",
    )
    db.add(quiz)
    db.commit()
    db.refresh(quiz)

    # Return questions WITHOUT correct_answer or explanation while quiz is active
    public_questions = [
        {
            "id": q["id"],
            "question_type": q["question_type"],
            "difficulty": q["difficulty"],
            "topic": q["topic"],
            "question_text": q["question_text"],
            "options": q.get("options", []),
            "hint": q.get("hint", ""),
            "marks": data.marks_per_question,
        }
        for q in q_list
    ]
    return {
        "quiz_id": quiz.id,
        "title": quiz.title,
        "instructions": quiz.instructions,
        "time_limit_minutes": quiz.time_limit_minutes,
        "total_marks": quiz.total_marks,
        "started_at": quiz.started_at,
        "expires_at": quiz.expires_at,
        "status": quiz.status,
        "questions": public_questions,
    }


@router.post("/quizzes/{quiz_id}/submit")
def submit_timed_quiz(
    quiz_id: str,
    data: QuizSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Evaluate quiz answers, record time taken, update TopicPerformance, and reveal explanations."""
    quiz = db.query(QuizSession).filter(QuizSession.id == quiz_id, QuizSession.user_id == current_user.id).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz session not found.")
    if quiz.status == "submitted":
        return json.loads(quiz.results_json or "{}")

    questions = json.loads(quiz.questions_json or "[]")
    eval_result = evaluate_quiz_answers(
        questions=questions,
        student_answers=data.answers,
        marks_per_question=quiz.marks_per_question,
        education_level=quiz.education_level,
    )

    now = datetime.now(timezone.utc)
    started = quiz.started_at
    if started and started.tzinfo is None:
        started = started.replace(tzinfo=timezone.utc)
    elapsed_sec = max(1, int((now - started).total_seconds())) if started else 0

    quiz.submitted_at = now
    quiz.time_taken_seconds = elapsed_sec
    quiz.score = eval_result["score"]
    quiz.accuracy_percent = eval_result["accuracy_percent"]
    quiz.answers_json = json.dumps(data.answers)
    quiz.status = "submitted"

    payload = {
        "quiz_id": quiz.id,
        "title": quiz.title,
        "subject": quiz.subject,
        "topic": quiz.topic,
        "time_taken_seconds": elapsed_sec,
        "status": "submitted",
        **eval_result,
    }
    quiz.results_json = json.dumps(payload)

    # Update TopicPerformance in Learning Brain for adaptive personalization
    tp = db.query(TopicPerformance).filter(
        TopicPerformance.user_id == current_user.id,
        TopicPerformance.topic_name == quiz.topic,
    ).first()
    if not tp:
        tp = TopicPerformance(
            user_id=current_user.id,
            topic_name=quiz.topic,
            attempts=0,
            correct_answers=0,
            accuracy_rate=0.0,
        )
        db.add(tp)
    tp.attempts += eval_result["total_questions"]
    tp.correct_answers += eval_result["correct_count"]
    tp.accuracy_rate = round((tp.correct_answers / max(1, tp.attempts)) * 100.0, 1)

    db.commit()
    return payload


@router.get("/quizzes/history")
def get_quiz_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Return student's quiz performance history."""
    rows = (
        db.query(QuizSession)
        .filter(QuizSession.user_id == current_user.id)
        .order_by(QuizSession.created_at.desc())
        .limit(30)
        .all()
    )
    return [
        {
            "quiz_id": q.id,
            "title": q.title,
            "subject": q.subject,
            "topic": q.topic,
            "question_type": q.question_type,
            "difficulty": q.difficulty,
            "score": q.score,
            "total_marks": q.total_marks,
            "accuracy_percent": q.accuracy_percent,
            "time_taken_seconds": q.time_taken_seconds,
            "status": q.status,
            "created_at": q.created_at,
        }
        for q in rows
    ]


@router.get("/quizzes/performance")
def get_quiz_performance(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(QuizSession).filter(QuizSession.user_id == current_user.id).order_by(QuizSession.created_at.desc()).all()
    submitted = [r for r in rows if r.status == "submitted"]
    tps = db.query(TopicPerformance).filter(TopicPerformance.user_id == current_user.id).all()
    weak_topics = [{"topic": tp.topic_name, "accuracy": tp.accuracy_rate, "attempts": tp.attempts} for tp in tps if tp.attempts > 0 and tp.accuracy_rate < 65.0]
    strong_topics = [{"topic": tp.topic_name, "accuracy": tp.accuracy_rate, "attempts": tp.attempts} for tp in tps if tp.attempts > 0 and tp.accuracy_rate >= 75.0]
    avg_acc = round(sum(r.accuracy_percent for r in submitted) / len(submitted), 1) if submitted else 0.0
    total_score = round(sum(r.score for r in submitted), 2)
    total_possible = round(sum(r.total_marks for r in submitted), 2)
    return {
        "total_quizzes": len(rows),
        "completed_quizzes": len(submitted),
        "average_accuracy": avg_acc,
        "total_score": total_score,
        "total_possible_marks": total_possible,
        "weak_topics": weak_topics,
        "strong_topics": strong_topics,
    }


@router.get("/quizzes/{quiz_id}")
def get_quiz_detail(quiz_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    quiz = db.query(QuizSession).filter(QuizSession.id == quiz_id, QuizSession.user_id == current_user.id).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz session not found.")
    if quiz.status == "submitted":
        return json.loads(quiz.results_json or "{}")
    q_list = json.loads(quiz.questions_json or "[]")
    return {
        "quiz_id": quiz.id,
        "title": quiz.title,
        "status": quiz.status,
        "expires_at": quiz.expires_at,
        "questions": [
            {
                "id": q["id"],
                "question_type": q["question_type"],
                "question_text": q["question_text"],
                "options": q.get("options", []),
                "hint": q.get("hint", ""),
            }
            for q in q_list
        ],
    }


@router.delete("/{question_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_question(question_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(GeneratedQuestion).filter(GeneratedQuestion.id == question_id, GeneratedQuestion.user_id == current_user.id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Question not found.")
    db.delete(q)
    db.commit()
    return None


@router.post("/{question_id}/improve")
def improve_question(
    question_id: str,
    data: QuestionImproveRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Explain, show step-by-step solution, generate similar, or adjust difficulty of a saved question."""
    q = db.query(GeneratedQuestion).filter(GeneratedQuestion.id == question_id, GeneratedQuestion.user_id == current_user.id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Question not found.")
    edu_lvl = getattr(current_user.profile, "education_category", "High School") if current_user.profile else "High School"
    res = improve_ai_question(
        question_text=q.question_text,
        correct_answer=q.correct_answer,
        explanation=q.explanation or "",
        action=data.action,
        question_type=q.question_type,
        difficulty=q.difficulty,
        education_level=edu_lvl,
        topic=q.topic or "",
    )
    if res.get("is_error"):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=res.get("error", "AI provider unavailable."))

    if "question" in res:
        item = res["question"]
        new_q = GeneratedQuestion(
            user_id=current_user.id,
            subject_id=q.subject_id,
            document_id=q.document_id,
            question_type=item["question_type"],
            difficulty=item["difficulty"],
            question_text=item["question_text"],
            options_json=json.dumps(item.get("options", [])),
            correct_answer=item["correct_answer"],
            explanation=item["explanation"],
            topic=item.get("topic", q.topic),
        )
        db.add(new_q)
        db.commit()
        db.refresh(new_q)
        return {"action": data.action, "question": _format_question(new_q)}
    return {"action": data.action, "content": res["content"]}


@router.patch("/quizzes/{quiz_id}/answers")
def autosave_quiz_answers(
    quiz_id: str,
    data: QuizSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    quiz = db.query(QuizSession).filter(QuizSession.id == quiz_id, QuizSession.user_id == current_user.id).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz session not found.")
    if quiz.status == "submitted":
        raise HTTPException(status_code=400, detail="Quiz already submitted.")
    quiz.answers_json = json.dumps(data.answers)
    db.commit()
    return {"quiz_id": quiz.id, "saved_count": len(data.answers)}


# ---------------- Dedicated /api/v1/quizzes Endpoints ----------------
@quizzes_router.post("", status_code=status.HTTP_201_CREATED)
def quizzes_create(data: QuizCreateRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return create_timed_quiz(data, current_user, db)


@quizzes_router.get("")
def quizzes_list(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_quiz_history(current_user, db)


@quizzes_router.get("/performance")
def quizzes_performance(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_quiz_performance(current_user, db)


@quizzes_router.get("/{quiz_id}")
def quizzes_detail(quiz_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_quiz_detail(quiz_id, current_user, db)


@quizzes_router.patch("/{quiz_id}/answers")
def quizzes_autosave(quiz_id: str, data: QuizSubmitRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return autosave_quiz_answers(quiz_id, data, current_user, db)


@quizzes_router.post("/{quiz_id}/submit")
def quizzes_submit(quiz_id: str, data: QuizSubmitRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return submit_timed_quiz(quiz_id, data, current_user, db)
