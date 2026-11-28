"""
Learnify AI 2.0 - Phase 7: AI Examination Centre Router
"""
import os
import json
import shutil
from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.routers.auth import get_current_user
from app.models.user import User
from app.models.examination import (
    Examination,
    ExaminationQuestion,
    ExaminationAttempt,
    StudentAnswer,
    EvaluationResult,
    QuestionBank,
    VivaSession,
    PreviousQuestionPaper,
    CodingSubmission
)
from app.schemas.examination import (
    ExamGenerateRequest,
    ExamSubmitRequest,
    AnswerItemInput,
    EvaluateAnswerRequest,
    GenerateBankQuestionsRequest,
    VivaStartRequest,
    VivaAnswerRequest,
    CodingSubmitRequest
)
from app.services.examination_service import (
    CODING_PROBLEMS,
    determine_adaptive_difficulty,
    build_question_templates,
    score_objective_answer,
    evaluate_descriptive_answer,
    start_viva_session,
    process_viva_answer,
    analyze_previous_question_paper,
    execute_code_in_sandbox,
    compute_exam_readiness
)
from app.services.document_service import UPLOAD_DIR

router = APIRouter(prefix="/exams", tags=["AI Examination Centre"])


def _format_question(q: ExaminationQuestion, include_answers: bool = False) -> dict:
    data = {
        "id": q.id,
        "question_order": q.question_order,
        "question_type": q.question_type,
        "difficulty": q.difficulty,
        "marks": q.marks,
        "question_text": q.question_text,
        "options": json.loads(q.options_json or "[]"),
        "topic": q.topic
    }
    if include_answers:
        data["correct_answer"] = q.correct_answer
        data["model_answer"] = q.model_answer
        data["explanation"] = q.explanation
    return data


# ==================== STATIC ROUTES FIRST ====================
@router.get("/readiness")
def get_exam_readiness(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Compute Exam Readiness report integrating Syllabus, Mock Exams, Learning Brain & Revisions."""
    rec = compute_exam_readiness(db, current_user.id)
    return {
        "overall_readiness_score": rec.overall_readiness_score,
        "syllabus_score": rec.syllabus_score,
        "mock_exam_score": rec.mock_exam_score,
        "mastery_score": rec.mastery_score,
        "consistency_score": rec.consistency_score,
        "subject_readiness": json.loads(rec.subject_readiness_json or "[]"),
        "weak_topics": json.loads(rec.weak_topics_json or "[]"),
        "revision_priorities": json.loads(rec.revision_priorities_json or "[]"),
        "disclaimer": rec.disclaimer,
        "computed_at": rec.computed_at
    }


@router.get("/question-bank")
def list_question_bank(
    subject_name: Optional[str] = Query(None),
    difficulty: Optional[str] = Query(None),
    question_type: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Search and filter centralized Question Bank."""
    q = db.query(QuestionBank).filter(QuestionBank.user_id == current_user.id)
    if subject_name:
        q = q.filter(QuestionBank.subject_name.ilike(f"%{subject_name}%"))
    if difficulty:
        q = q.filter(QuestionBank.difficulty == difficulty)
    if question_type:
        q = q.filter(QuestionBank.question_type == question_type)
    if search:
        q = q.filter(QuestionBank.question_text.ilike(f"%{search}%"))

    items = q.order_by(QuestionBank.created_at.desc()).all()
    return [
        {
            "id": item.id,
            "subject_name": item.subject_name,
            "unit": item.unit,
            "topic": item.topic,
            "difficulty": item.difficulty,
            "question_type": item.question_type,
            "marks": item.marks,
            "question_text": item.question_text,
            "options": json.loads(item.options_json or "[]"),
            "correct_answer": item.correct_answer,
            "explanation": item.explanation,
            "is_saved": item.is_saved
        }
        for item in items
    ]


@router.post("/generate-questions", status_code=status.HTTP_201_CREATED)
def generate_bank_questions(
    data: GenerateBankQuestionsRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate questions and store them into the centralized Question Bank."""
    eff_diff = determine_adaptive_difficulty(db, current_user.id, data.difficulty, data.topic)
    templates = build_question_templates(data.subject_name, [data.topic], data.question_types, eff_diff, 20.0)
    created = []
    for t in templates:
        qb = QuestionBank(
            user_id=current_user.id,
            subject_name=data.subject_name,
            unit=data.unit,
            topic=t["topic"],
            difficulty=t["difficulty"],
            question_type=t["question_type"],
            marks=t["marks"],
            question_text=t["question_text"],
            options_json=json.dumps(t["options"]),
            correct_answer=t["correct_answer"],
            explanation=t["explanation"]
        )
        db.add(qb)
        created.append(qb)
    db.commit()
    for c in created:
        db.refresh(c)
    return [
        {
            "id": c.id,
            "question_type": c.question_type,
            "difficulty": c.difficulty,
            "question_text": c.question_text,
            "options": json.loads(c.options_json or "[]"),
            "correct_answer": c.correct_answer,
            "explanation": c.explanation
        }
        for c in created
    ]


@router.post("/evaluate-answer")
def evaluate_answer_endpoint(
    data: EvaluateAnswerRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Evaluate a descriptive student answer against rubric criteria (marked as AI estimate)."""
    res = evaluate_descriptive_answer(
        data.question_text,
        data.student_answer,
        data.model_answer,
        data.max_marks,
        data.rubric_keywords
    )
    ev = EvaluationResult(
        user_id=current_user.id,
        question_text=data.question_text,
        student_answer_text=data.student_answer,
        marks_obtained=res["marks_obtained"],
        max_marks=res["max_marks"],
        is_ai_estimate=True,
        rubric_breakdown_json=json.dumps(res["rubric_breakdown"]),
        missing_concepts_json=json.dumps(res["missing_concepts"]),
        incorrect_statements_json=json.dumps(res["incorrect_statements"]),
        suggested_improvements=res["suggested_improvements"],
        model_answer=res["model_answer"]
    )
    db.add(ev)
    db.commit()
    return res


@router.post("/viva/start", status_code=status.HTTP_201_CREATED)
def viva_start(
    data: VivaStartRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Start an interactive AI Viva Examination session."""
    session = start_viva_session(db, current_user.id, data.subject_name, data.topic, data.difficulty)
    return {
        "viva_session_id": session.id,
        "subject_name": session.subject_name,
        "topic": session.topic,
        "difficulty": session.difficulty,
        "status": session.status,
        "messages": [
            {"role": m.role, "content": m.content, "created_at": m.created_at}
            for m in session.messages
        ]
    }


@router.post("/viva/answer")
def viva_answer(
    data: VivaAnswerRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Submit a viva response, receive evaluation, and get adaptive follow-up question."""
    session = db.query(VivaSession).filter(VivaSession.id == data.viva_session_id, VivaSession.user_id == current_user.id).first()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Viva session not found.")
    if session.status == "Completed":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Viva session is already completed.")

    return process_viva_answer(db, session, data.answer_text)


@router.post("/analyze-paper")
async def analyze_paper(
    file: UploadFile = File(...),
    subject_name: str = Form("General Engineering"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload previous question paper (PDF/DOCX/Image/TXT) and extract topic & mark distribution."""
    ext = os.path.splitext(file.filename)[1].lower()
    user_dir = os.path.join(UPLOAD_DIR, current_user.id, "papers")
    os.makedirs(user_dir, exist_ok=True)
    path = os.path.join(user_dir, f"{int(datetime.now().timestamp())}_{file.filename}")
    with open(path, "wb") as buf:
        shutil.copyfileobj(file.file, buf)

    analysis = analyze_previous_question_paper(path, ext, subject_name)
    record = PreviousQuestionPaper(
        user_id=current_user.id,
        filename=file.filename,
        file_type=ext.replace(".", ""),
        subject_name=subject_name,
        extracted_questions_json=json.dumps(analysis["extracted_questions"]),
        topic_distribution_json=json.dumps(analysis["topic_distribution"]),
        repeated_concepts_json=json.dumps(analysis["repeated_concepts"]),
        analysis_disclaimer=analysis["disclaimer"]
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return {
        "id": record.id,
        "filename": record.filename,
        "subject_name": record.subject_name,
        **analysis
    }


@router.get("/coding/problems")
def get_coding_problems(current_user: User = Depends(get_current_user)):
    """Return built-in programming problems with sample test cases."""
    return [
        {
            "title": p["title"],
            "difficulty": p["difficulty"],
            "description": p["description"],
            "starter_python": p["starter_python"],
            "sample_cases": [tc for tc in p["test_cases"] if tc["is_sample"]]
        }
        for p in CODING_PROBLEMS
    ]


@router.post("/coding/submit")
def submit_coding_solution(
    data: CodingSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Execute student code inside an isolated subprocess sandbox and persist submission."""
    res = execute_code_in_sandbox(data.language, data.source_code, data.problem_title)
    sub = CodingSubmission(
        user_id=current_user.id,
        problem_title=data.problem_title,
        language=data.language,
        source_code=data.source_code,
        status=res["status"],
        passed_cases=res["passed_cases"],
        total_cases=res["total_cases"],
        execution_time_ms=res["execution_time_ms"],
        stdout=res["stdout"],
        stderr=res["stderr"]
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return {
        "id": sub.id,
        "problem_title": sub.problem_title,
        "language": sub.language,
        **res
    }


# ==================== EXAMINATION CRUD & MOCK EXAM ENGINE ====================
@router.post("/generate", status_code=status.HTTP_201_CREATED)
def generate_examination(
    data: ExamGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate a configurable university question paper with separate answer keys."""
    is_adaptive = (data.difficulty == "Adaptive")
    eff_diff = determine_adaptive_difficulty(db, current_user.id, data.difficulty, data.topics[0] if data.topics else None)
    q_templates = build_question_templates(data.subject_name, data.topics, data.question_types, eff_diff, data.total_marks)

    exam = Examination(
        user_id=current_user.id,
        subject_id=data.subject_id,
        title=data.title or f"{data.subject_name} — {data.pattern_name}",
        subject_name=data.subject_name,
        semester=data.semester,
        unit=data.unit,
        topics_json=json.dumps(data.topics),
        duration_minutes=data.duration_minutes,
        total_marks=sum(q["marks"] for q in q_templates),
        difficulty=eff_diff,
        pattern_name=data.pattern_name,
        is_adaptive=is_adaptive
    )
    db.add(exam)
    db.flush()

    created_qs = []
    for qt in q_templates:
        eq = ExaminationQuestion(
            examination_id=exam.id,
            question_order=qt["question_order"],
            question_type=qt["question_type"],
            difficulty=qt["difficulty"],
            marks=qt["marks"],
            question_text=qt["question_text"],
            options_json=json.dumps(qt["options"]),
            correct_answer=qt["correct_answer"],
            model_answer=qt["model_answer"],
            explanation=qt["explanation"],
            rubric_keywords_json=json.dumps(qt["rubric_keywords"]),
            topic=qt["topic"]
        )
        db.add(eq)
        created_qs.append(eq)

        # Also index into centralized QuestionBank
        db.add(QuestionBank(
            user_id=current_user.id,
            subject_id=data.subject_id,
            subject_name=data.subject_name,
            unit=data.unit,
            topic=qt["topic"],
            difficulty=qt["difficulty"],
            question_type=qt["question_type"],
            marks=qt["marks"],
            question_text=qt["question_text"],
            options_json=json.dumps(qt["options"]),
            correct_answer=qt["correct_answer"],
            explanation=qt["explanation"]
        ))

    db.commit()
    db.refresh(exam)
    return {
        "id": exam.id,
        "title": exam.title,
        "subject_name": exam.subject_name,
        "difficulty": exam.difficulty,
        "is_adaptive": exam.is_adaptive,
        "duration_minutes": exam.duration_minutes,
        "total_marks": exam.total_marks,
        "questions": [_format_question(q, include_answers=True) for q in exam.questions]
    }


@router.get("")
def list_examinations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List student's generated examinations and attempt counts."""
    exams = db.query(Examination).filter(Examination.user_id == current_user.id).order_by(Examination.created_at.desc()).all()
    return [
        {
            "id": e.id,
            "title": e.title,
            "subject_name": e.subject_name,
            "difficulty": e.difficulty,
            "duration_minutes": e.duration_minutes,
            "total_marks": e.total_marks,
            "question_count": len(e.questions),
            "attempts_count": len(e.attempts),
            "created_at": e.created_at
        }
        for e in exams
    ]


@router.get("/{exam_id}")
def get_examination_detail(
    exam_id: str,
    include_answers: bool = Query(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Fetch examination instructions and questions."""
    exam = db.query(Examination).filter(Examination.id == exam_id, Examination.user_id == current_user.id).first()
    if not exam:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Examination not found.")

    return {
        "id": exam.id,
        "title": exam.title,
        "subject_name": exam.subject_name,
        "difficulty": exam.difficulty,
        "duration_minutes": exam.duration_minutes,
        "total_marks": exam.total_marks,
        "instructions": exam.instructions,
        "questions": [_format_question(q, include_answers=include_answers) for q in exam.questions]
    }


@router.post("/{exam_id}/start", status_code=status.HTTP_201_CREATED)
def start_examination_attempt(
    exam_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Start a timed mock examination attempt."""
    exam = db.query(Examination).filter(Examination.id == exam_id, Examination.user_id == current_user.id).first()
    if not exam:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Examination not found.")

    attempt = ExaminationAttempt(
        examination_id=exam.id,
        user_id=current_user.id,
        status="In Progress",
        max_score=exam.total_marks
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)

    return {
        "attempt_id": attempt.id,
        "examination_id": exam.id,
        "duration_minutes": exam.duration_minutes,
        "started_at": attempt.started_at,
        "questions": [_format_question(q, include_answers=False) for q in exam.questions]
    }


@router.post("/{exam_id}/autosave")
def autosave_answer(
    exam_id: str,
    attempt_id: str = Query(...),
    data: AnswerItemInput = ...,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Auto-save student's in-progress answer or mark-for-review state."""
    attempt = db.query(ExaminationAttempt).filter(
        ExaminationAttempt.id == attempt_id,
        ExaminationAttempt.examination_id == exam_id,
        ExaminationAttempt.user_id == current_user.id
    ).first()
    if not attempt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attempt not found.")

    ans = db.query(StudentAnswer).filter(
        StudentAnswer.attempt_id == attempt.id,
        StudentAnswer.question_id == data.question_id
    ).first()
    if not ans:
        ans = StudentAnswer(attempt_id=attempt.id, question_id=data.question_id)
        db.add(ans)

    ans.answer_text = data.answer_text
    ans.selected_options_json = json.dumps(data.selected_options or [])
    ans.is_marked_for_review = data.is_marked_for_review
    db.commit()
    return {"status": "saved", "question_id": data.question_id}


@router.post("/{exam_id}/submit")
def submit_examination(
    exam_id: str,
    data: ExamSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Submit mock exam, deterministically score objective questions, and estimate descriptive scores."""
    exam = db.query(Examination).filter(Examination.id == exam_id, Examination.user_id == current_user.id).first()
    if not exam:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Examination not found.")

    attempt = db.query(ExaminationAttempt).filter(
        ExaminationAttempt.id == data.attempt_id,
        ExaminationAttempt.examination_id == exam.id,
        ExaminationAttempt.user_id == current_user.id
    ).first()
    if not attempt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attempt not found.")

    q_map = {q.id: q for q in exam.questions}
    ans_map = {a.question_id: a for a in data.answers}

    total_awarded = 0.0
    max_total = sum(q.marks for q in exam.questions)

    for qid, q in q_map.items():
        provided = ans_map.get(qid)
        ans_text = provided.answer_text if provided else ""
        sel_opts = provided.selected_options if provided else []
        is_review = provided.is_marked_for_review if provided else False

        sa = db.query(StudentAnswer).filter(StudentAnswer.attempt_id == attempt.id, StudentAnswer.question_id == qid).first()
        if not sa:
            sa = StudentAnswer(attempt_id=attempt.id, question_id=qid)
            db.add(sa)

        sa.answer_text = ans_text
        sa.selected_options_json = json.dumps(sel_opts or [])
        sa.is_marked_for_review = is_review
        sa.max_marks = q.marks

        if q.question_type in ("MCQ", "Multiple Select", "True or False", "Fill in the blanks", "Numerical"):
            is_corr, marks = score_objective_answer(q, ans_text, sel_opts)
            sa.is_objective_correct = is_corr
            sa.marks_awarded = marks
            sa.is_ai_estimate = False
        else:
            rubric_kws = json.loads(q.rubric_keywords_json or "[]")
            ev = evaluate_descriptive_answer(q.question_text, ans_text or "", q.model_answer or q.correct_answer, q.marks, rubric_kws)
            sa.marks_awarded = ev["marks_obtained"]
            sa.is_ai_estimate = True

        total_awarded += sa.marks_awarded

    attempt.status = "Auto-Submitted" if data.is_auto_submitted else "Submitted"
    attempt.submitted_at = datetime.now(timezone.utc)
    attempt.time_spent_seconds = data.time_spent_seconds
    attempt.total_score = round(total_awarded, 2)
    attempt.max_score = round(max_total, 2)
    attempt.percentage = round((total_awarded / max_total) * 100.0, 1) if max_total > 0 else 0.0
    attempt.adaptive_feedback = (
        "Strong mastery! Recommend advancing to Hard/Application questions."
        if attempt.percentage >= 75 else
        ("Moderate mastery. Review incorrect questions and attempt intermediate practice."
         if attempt.percentage >= 45 else
         "Foundation needs reinforcement. Recommend Learn Mode & Easy-level revision.")
    )

    if current_user.profile:
        current_user.profile.xp_points = (current_user.profile.xp_points or 0) + 50

    db.commit()
    db.refresh(attempt)
    return {
        "attempt_id": attempt.id,
        "status": attempt.status,
        "total_score": attempt.total_score,
        "max_score": attempt.max_score,
        "percentage": attempt.percentage,
        "adaptive_feedback": attempt.adaptive_feedback
    }


@router.get("/{exam_id}/results")
def get_examination_results(
    exam_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve all attempt results and question-by-question breakdown for an examination."""
    exam = db.query(Examination).filter(Examination.id == exam_id, Examination.user_id == current_user.id).first()
    if not exam:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Examination not found.")

    attempts = db.query(ExaminationAttempt).filter(
        ExaminationAttempt.examination_id == exam.id,
        ExaminationAttempt.user_id == current_user.id
    ).order_by(ExaminationAttempt.started_at.desc()).all()

    return {
        "examination_id": exam.id,
        "title": exam.title,
        "subject_name": exam.subject_name,
        "attempts": [
            {
                "attempt_id": a.id,
                "status": a.status,
                "total_score": a.total_score,
                "max_score": a.max_score,
                "percentage": a.percentage,
                "time_spent_seconds": a.time_spent_seconds,
                "adaptive_feedback": a.adaptive_feedback,
                "submitted_at": a.submitted_at,
                "answers": [
                    {
                        "question_id": ans.question_id,
                        "question_text": ans.question.question_text if ans.question else "",
                        "question_type": ans.question.question_type if ans.question else "",
                        "student_answer": ans.answer_text,
                        "correct_answer": ans.question.correct_answer if ans.question else "",
                        "explanation": ans.question.explanation if ans.question else "",
                        "marks_awarded": ans.marks_awarded,
                        "max_marks": ans.max_marks,
                        "is_ai_estimate": ans.is_ai_estimate
                    }
                    for ans in a.answers
                ]
            }
            for a in attempts
        ]
    }
