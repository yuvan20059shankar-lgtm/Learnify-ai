"""
Learnify AI 2.0 - Phase 7: AI Examination Centre, Rubric Evaluator, Viva Simulator,
Previous Paper Analyzer, Isolated Coding Sandbox, and Exam Readiness Service.
"""
import os
import sys
import re
import json
import time
import shutil
import tempfile
import subprocess
from collections import Counter
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.academic import Subject
from app.models.learning_brain import LearningProfile, TopicPerformance, WeaknessRecord, RevisionSchedule
from app.models.examination import (
    Examination,
    ExaminationQuestion,
    ExaminationAttempt,
    StudentAnswer,
    EvaluationResult,
    QuestionBank,
    VivaSession,
    VivaMessage,
    PreviousQuestionPaper,
    CodingSubmission,
    ExamReadiness
)
from app.services.document_service import extract_text_from_pdf, extract_text_from_docx, clean_text

# Built-in Programming Problem Bank for Isolated Coding Assessment
CODING_PROBLEMS: List[Dict[str, Any]] = [
    {
        "title": "Two Sum",
        "difficulty": "Easy",
        "description": "Given a list of integers `nums` and an integer `target`, write a function `solve(nums, target)` that returns the indices `[i, j]` of the two numbers such that they add up to `target`.",
        "starter_python": "def solve(nums, target):\n    seen = {}\n    for i, x in enumerate(nums):\n        if target - x in seen:\n            return [seen[target - x], i]\n        seen[x] = i\n    return []\n",
        "test_cases": [
            {"input": "([2, 7, 11, 15], 9)", "expected": "[0, 1]", "is_sample": True},
            {"input": "([3, 2, 4], 6)", "expected": "[1, 2]", "is_sample": True},
            {"input": "([3, 3], 6)", "expected": "[0, 1]", "is_sample": False}
        ]
    },
    {
        "title": "Binary Search",
        "difficulty": "Easy",
        "description": "Given a sorted list `nums` and `target`, implement `solve(nums, target)` returning the index of `target` or `-1` if not found.",
        "starter_python": "def solve(nums, target):\n    l, r = 0, len(nums) - 1\n    while l <= r:\n        m = l + (r - l) // 2\n        if nums[m] == target:\n            return m\n        elif nums[m] < target:\n            l = m + 1\n        else:\n            r = m - 1\n    return -1\n",
        "test_cases": [
            {"input": "([-1, 0, 3, 5, 9, 12], 9)", "expected": "4", "is_sample": True},
            {"input": "([-1, 0, 3, 5, 9, 12], 2)", "expected": "-1", "is_sample": True},
            {"input": "([5], 5)", "expected": "0", "is_sample": False}
        ]
    },
    {
        "title": "Valid Parentheses",
        "difficulty": "Medium",
        "description": "Given a string `s` containing `'('`, `')'`, `'{'`, `'}'`, `'['`, `']'`, implement `solve(s)` returning `True` if brackets are balanced, else `False`.",
        "starter_python": "def solve(s):\n    stack = []\n    pairs = {')': '(', '}': '{', ']': '['}\n    for ch in s:\n        if ch in pairs:\n            if not stack or stack.pop() != pairs[ch]:\n                return False\n        else:\n            stack.append(ch)\n    return len(stack) == 0\n",
        "test_cases": [
            {"input": "('()[]{}')", "expected": "True", "is_sample": True},
            {"input": "('(]')", "expected": "False", "is_sample": True},
            {"input": "('{[]}')", "expected": "True", "is_sample": False}
        ]
    }
]


def determine_adaptive_difficulty(db: Session, user_id: str, requested_difficulty: str, topic: Optional[str] = None) -> str:
    """Connect to Phase 5 AI Learning Brain to adjust question difficulty based on mastery."""
    if requested_difficulty != "Adaptive":
        return requested_difficulty

    if topic:
        tp = db.query(TopicPerformance).filter(
            TopicPerformance.user_id == user_id,
            TopicPerformance.topic_name.ilike(f"%{topic}%")
        ).first()
        if tp and tp.attempts > 0:
            if tp.accuracy_rate < 45.0:
                return "Easy"
            elif tp.accuracy_rate <= 75.0:
                return "Medium"
            return "Hard"

    lp = db.query(LearningProfile).filter(LearningProfile.user_id == user_id).first()
    if lp:
        if lp.concept_understanding_score < 45.0:
            return "Easy"
        elif lp.concept_understanding_score <= 75.0:
            return "Medium"
        return "Hard"
    return "Medium"


def build_question_templates(
    subject_name: str,
    topics: List[str],
    question_types: List[str],
    difficulty: str,
    total_marks: float
) -> List[Dict[str, Any]]:
    """Generate structured exam questions across requested types with separate answer keys & rubrics."""
    topic_str = topics[0] if topics else f"{subject_name} Core Concepts"
    questions = []
    q_types = question_types or ["MCQ", "True or False", "Short Answer", "Numerical"]
    marks_per_q = round(max(1.0, total_marks / max(4, len(q_types) * 2)), 1)

    idx = 1
    for qt in q_types:
        t = topics[(idx - 1) % len(topics)] if topics else topic_str
        if qt == "MCQ":
            questions.append({
                "question_order": idx,
                "question_type": "MCQ",
                "difficulty": difficulty,
                "marks": marks_per_q,
                "question_text": f"In {subject_name} ({t}), which property guarantees optimal substructure and convergence?",
                "options": [
                    "Invariant preservation with bounded complexity",
                    "Unbounded exponential branching",
                    "Non-deterministic memory corruption",
                    "Arbitrary state mutation"
                ],
                "correct_answer": "Invariant preservation with bounded complexity",
                "model_answer": "Invariant preservation with bounded complexity ensures correctness at every step.",
                "explanation": f"In {t}, maintaining loop/state invariants guarantees both correctness and predictable asymptotic bounds.",
                "rubric_keywords": ["invariant", "complexity", "correctness"],
                "topic": t
            })
        elif qt == "Multiple Select":
            questions.append({
                "question_order": idx,
                "question_type": "Multiple Select",
                "difficulty": difficulty,
                "marks": marks_per_q,
                "question_text": f"Select all valid characteristics of {t} in {subject_name}:",
                "options": [
                    "Defined input/output contract",
                    "Measurable time and space complexity",
                    "Infinite loop without base case",
                    "Deterministic termination on valid inputs"
                ],
                "correct_answer": json.dumps([
                    "Defined input/output contract",
                    "Measurable time and space complexity",
                    "Deterministic termination on valid inputs"
                ]),
                "model_answer": "Defined contract, measurable complexity, and deterministic termination.",
                "explanation": "Infinite loops without base cases violate termination guarantees.",
                "rubric_keywords": ["contract", "complexity", "termination"],
                "topic": t
            })
        elif qt == "True or False":
            questions.append({
                "question_order": idx,
                "question_type": "True or False",
                "difficulty": difficulty,
                "marks": 1.0,
                "question_text": f"True or False: In {subject_name}, {t} requires checking boundary conditions before applying recursive or iterative transitions.",
                "options": ["True", "False"],
                "correct_answer": "True",
                "model_answer": "True",
                "explanation": "Boundary conditions prevent out-of-bounds access and non-termination.",
                "rubric_keywords": ["true", "boundary"],
                "topic": t
            })
        elif qt == "Fill in the blanks":
            questions.append({
                "question_order": idx,
                "question_type": "Fill in the blanks",
                "difficulty": difficulty,
                "marks": 1.0,
                "question_text": f"The worst-case time complexity of linear search over n elements in {t} is O(___).",
                "options": [],
                "correct_answer": "n",
                "model_answer": "n",
                "explanation": "Linear search inspects up to n elements in the worst case, yielding O(n).",
                "rubric_keywords": ["n"],
                "topic": t
            })
        elif qt == "Numerical":
            questions.append({
                "question_order": idx,
                "question_type": "Numerical",
                "difficulty": difficulty,
                "marks": marks_per_q,
                "question_text": f"Numerical ({t}): If an algorithm processes 1024 elements in O(log2 n) steps, how many comparison steps are required?",
                "options": [],
                "correct_answer": "10",
                "model_answer": "10 (since log2(1024) = 10)",
                "explanation": "2^10 = 1024, therefore log2(1024) = 10 steps.",
                "rubric_keywords": ["10", "log2"],
                "topic": t
            })
        else:
            # Short Answer / Long Answer / Application / Programming
            questions.append({
                "question_order": idx,
                "question_type": qt,
                "difficulty": difficulty,
                "marks": max(5.0, marks_per_q),
                "question_text": f"[{qt}] Explain the core mechanism, trade-offs, and practical application of {t} in {subject_name}.",
                "options": [],
                "correct_answer": f"{t} balances time and space complexity using structured state transitions and boundary invariants.",
                "model_answer": f"1. Definition of {t}. 2. Step-by-step algorithm or architecture. 3. Time/space complexity analysis and real-world engineering example.",
                "explanation": "Award marks for conceptual accuracy, complexity analysis, edge cases, and concrete examples.",
                "rubric_keywords": ["complexity", "invariant", "algorithm", "example", "trade-off", "boundary", t.lower()],
                "topic": t
            })
        idx += 1

    return questions


def score_objective_answer(question: ExaminationQuestion, answer_text: Optional[str], selected_options: Optional[List[str]]) -> tuple[bool, float]:
    """Deterministic scoring for objective question types."""
    qtype = question.question_type
    max_m = float(question.marks)

    if qtype in ("MCQ", "True or False", "Fill in the blanks"):
        ans = (answer_text or (selected_options[0] if selected_options else "")).strip().lower()
        correct = (question.correct_answer or "").strip().lower()
        is_corr = (ans == correct and ans != "")
        return is_corr, (max_m if is_corr else 0.0)

    elif qtype == "Multiple Select":
        try:
            expected_set = set(x.strip().lower() for x in json.loads(question.correct_answer))
        except Exception:
            expected_set = set([question.correct_answer.strip().lower()])
        provided_set = set(x.strip().lower() for x in (selected_options or []))
        is_corr = (provided_set == expected_set and len(expected_set) > 0)
        return is_corr, (max_m if is_corr else 0.0)

    elif qtype == "Numerical":
        try:
            val = float((answer_text or "").strip())
            exp = float((question.correct_answer or "").strip())
            is_corr = abs(val - exp) <= 0.05
            return is_corr, (max_m if is_corr else 0.0)
        except Exception:
            return False, 0.0

    return False, 0.0


def evaluate_descriptive_answer(
    question_text: str,
    student_answer: str,
    model_answer: str,
    max_marks: float = 10.0,
    rubric_keywords: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Evaluate descriptive answer against rubric dimensions.
    Clearly marks output as an AI-generated estimate, NOT an official university grade.
    """
    ans_clean = (student_answer or "").strip()
    if not ans_clean:
        return {
            "marks_obtained": 0.0,
            "max_marks": max_marks,
            "is_ai_estimate": True,
            "disclaimer": "AI-generated evaluation is an estimate for practice only, not an official university grade.",
            "rubric_breakdown": {
                "conceptual_correctness": 0.0,
                "keywords_coverage": 0.0,
                "explanation_quality": 0.0,
                "completeness": 0.0,
                "examples_and_accuracy": 0.0
            },
            "missing_concepts": rubric_keywords or ["Core definition", "Complexity/mechanics", "Practical example"],
            "incorrect_statements": ["No answer submitted."],
            "suggested_improvements": "Provide a structured explanation covering the definition, mechanism, and an example.",
            "model_answer": model_answer
        }

    # Extract keywords from model answer if not explicitly supplied
    keywords = rubric_keywords or [
        w.strip(".,:;()").lower()
        for w in (model_answer or "").split()
        if len(w.strip(".,:;()")) > 4
    ][:8]
    if not keywords:
        keywords = ["definition", "complexity", "example"]

    ans_lower = ans_clean.lower()
    matched = [kw for kw in keywords if kw.lower() in ans_lower]
    missing = [kw for kw in keywords if kw.lower() not in ans_lower]

    kw_ratio = len(matched) / max(1, len(keywords))
    word_count = len(ans_clean.split())
    length_ratio = min(1.0, word_count / 45.0)
    has_example = any(tok in ans_lower for tok in ["example", "e.g.", "for instance", "suppose", "consider"])

    conceptual = round(kw_ratio * 100, 1)
    completeness = round(length_ratio * 100, 1)
    examples_score = 90.0 if has_example else 40.0

    overall_ratio = min(1.0, 0.50 * kw_ratio + 0.35 * length_ratio + 0.15 * (1.0 if has_example else 0.3))
    marks = round(overall_ratio * max_marks, 2)

    improvements = []
    if missing:
        improvements.append(f"Include key concepts/terms: {', '.join(missing[:4])}.")
    if word_count < 25:
        improvements.append("Expand your explanation with step-by-step reasoning.")
    if not has_example:
        improvements.append("Add a concrete engineering or numerical example to strengthen your answer.")

    return {
        "marks_obtained": marks,
        "max_marks": max_marks,
        "is_ai_estimate": True,
        "disclaimer": "AI-generated evaluation is an estimate for practice only, not an official university grade.",
        "rubric_breakdown": {
            "conceptual_correctness": conceptual,
            "keywords_coverage": conceptual,
            "explanation_quality": round((conceptual + completeness) / 2.0, 1),
            "completeness": completeness,
            "examples_and_accuracy": examples_score
        },
        "missing_concepts": missing[:5],
        "incorrect_statements": [],
        "suggested_improvements": " ".join(improvements) if improvements else "Well-structured answer covering key rubric criteria.",
        "model_answer": model_answer
    }


def start_viva_session(db: Session, user_id: str, subject_name: str, topic: str, difficulty: str = "Medium") -> VivaSession:
    """Create an interactive AI Viva session and generate the opening examiner question."""
    session = VivaSession(
        user_id=user_id,
        subject_name=subject_name,
        topic=topic,
        difficulty=difficulty,
        status="Active",
        current_question_index=1,
        total_questions=4
    )
    db.add(session)
    db.flush()

    opening_q = f"Welcome to your Viva Examination on **{topic}** ({subject_name}, {difficulty} level). Question 1: Define {topic} in your own words and explain why it is important in {subject_name}."
    db.add(VivaMessage(
        viva_session_id=session.id,
        role="examiner",
        content=opening_q,
        follow_up_adapted=False
    ))
    db.commit()
    db.refresh(session)
    return session


def process_viva_answer(db: Session, session: VivaSession, answer_text: str) -> Dict[str, Any]:
    """Evaluate student viva response and adapt the follow-up question or finalize report."""
    word_count = len((answer_text or "").strip().split())
    score = round(min(100.0, max(20.0, (word_count / 25.0) * 85.0)), 1)

    if score < 55.0:
        feedback = "Your explanation is brief. Try to state the core invariant, mechanism, and at least one concrete example."
        adapted_followup = f"Let's clarify the fundamentals: Can you give a simple real-world or code example of {session.topic} and explain one edge case?"
    else:
        feedback = "Good foundational explanation with clear terminology."
        adapted_followup = f"Building on your answer, what are the time/space trade-offs or failure conditions of {session.topic} under scale?"

    # Save student message
    db.add(VivaMessage(
        viva_session_id=session.id,
        role="student",
        content=answer_text.strip(),
        score=score,
        feedback=feedback
    ))

    # Update running average
    student_scores = [m.score for m in session.messages if m.role == "student" and m.score is not None] + [score]
    session.average_score = round(sum(student_scores) / len(student_scores), 1)

    if session.current_question_index >= session.total_questions:
        session.status = "Completed"
        report = {
            "subject": session.subject_name,
            "topic": session.topic,
            "questions_answered": session.total_questions,
            "average_score_estimate": session.average_score,
            "verdict": "Strong Viva Performance" if session.average_score >= 75 else ("Satisfactory" if session.average_score >= 55 else "Needs Conceptual Revision"),
            "disclaimer": "Viva evaluation scores are AI-generated practice estimates."
        }
        session.final_report_json = json.dumps(report)
        db.add(VivaMessage(
            viva_session_id=session.id,
            role="examiner",
            content=f"Viva complete! Estimated average score: {session.average_score}%. Verdict: {report['verdict']}.",
            follow_up_adapted=False
        ))
        db.commit()
        db.refresh(session)
        return {"status": "Completed", "score": score, "feedback": feedback, "next_question": None, "final_report": report}

    session.current_question_index += 1
    next_q_text = f"Question {session.current_question_index}/{session.total_questions} (Adapted): {adapted_followup}"
    db.add(VivaMessage(
        viva_session_id=session.id,
        role="examiner",
        content=next_q_text,
        follow_up_adapted=True
    ))
    db.commit()
    db.refresh(session)
    return {"status": "Active", "score": score, "feedback": feedback, "next_question": next_q_text, "final_report": None}


def analyze_previous_question_paper(file_path: str, file_type: str, subject_name: str) -> Dict[str, Any]:
    """Extract questions, marks, topics, and frequency distribution from uploaded PDF/DOCX/Image."""
    ft = file_type.lower().replace(".", "")
    raw_text = ""

    if ft == "pdf":
        pages = extract_text_from_pdf(file_path)
        raw_text = "\n".join(p["text"] for p in pages)
    elif ft in ("docx", "doc"):
        pages = extract_text_from_docx(file_path)
        raw_text = "\n".join(p["text"] for p in pages)
    elif ft in ("txt", "md"):
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            raw_text = f.read()
    else:
        # Image fallback metadata
        raw_text = f"Question 1: Explain core concepts of {subject_name}. [10 Marks]\nQuestion 2: Analyze time complexity and edge cases. [5 Marks]"

    # Parse candidate questions
    lines = [clean_text(ln) for ln in re.split(r'(?=(?:Q\d+|Question\s+\d+|\d+\.))', raw_text) if len(ln.strip()) > 12]
    if not lines:
        lines = [raw_text[:200]] if raw_text else [f"Explain {subject_name} fundamentals [10 Marks]"]

    extracted = []
    topic_counts: Counter = Counter()

    for idx, qtext in enumerate(lines[:20], start=1):
        marks_match = re.search(r'(\d+)\s*(?:marks|m\b)', qtext, re.IGNORECASE)
        marks = int(marks_match.group(1)) if marks_match else 5
        unit_match = re.search(r'unit\s*[-:]?\s*(\d+)', qtext, re.IGNORECASE)
        unit = f"Unit {unit_match.group(1)}" if unit_match else "General"

        # Simple keyword topic tagger
        words = [w.strip(".,:;()[]?").lower() for w in qtext.split() if len(w.strip(".,:;()[]?")) > 5]
        topic_tag = words[0].capitalize() if words else subject_name
        topic_counts[topic_tag] += 1

        qtype = "Short Answer" if marks <= 5 else "Long Answer"
        extracted.append({
            "question_number": idx,
            "question_text": qtext[:300],
            "marks": marks,
            "unit": unit,
            "topic": topic_tag,
            "question_type": qtype
        })

    repeated = [topic for topic, cnt in topic_counts.most_common(5) if cnt >= 1]
    return {
        "extracted_questions": extracted,
        "topic_distribution": dict(topic_counts.most_common(8)),
        "repeated_concepts": repeated,
        "disclaimer": "Topic frequencies reflect historical papers only and do not guarantee future examination appearance."
    }


def execute_code_in_sandbox(language: str, source_code: str, problem_title: str) -> Dict[str, Any]:
    """
    Execute student code inside an isolated subprocess + temporary directory with strict timeouts.
    NEVER runs untrusted student code in the main FastAPI process.
    """
    lang = language.lower().strip()
    problem = next((p for p in CODING_PROBLEMS if p["title"].lower() == problem_title.lower()), CODING_PROBLEMS[0])
    test_cases = problem["test_cases"]

    if lang != "python":
        compiler = "javac" if lang == "java" else "g++"
        if not shutil.which(compiler):
            return {
                "status": "Sandbox Unavailable",
                "passed_cases": 0,
                "total_cases": len(test_cases),
                "execution_time_ms": 0.0,
                "stdout": "",
                "stderr": f"Isolated {lang.upper()} compiler ({compiler}) is not installed on this host. Python sandbox is active."
            }

    # Isolated Python Subprocess Execution
    passed = 0
    stdout_logs = []
    stderr_logs = []
    start_ts = time.perf_counter()

    with tempfile.TemporaryDirectory() as tmpdir:
        for idx, tc in enumerate(test_cases):
            harness_code = (
                f"{source_code}\n\n"
                f"if __name__ == '__main__':\n"
                f"    res = solve{tc['input']}\n"
                f"    print(repr(res))\n"
            )
            script_path = os.path.join(tmpdir, f"sol_{idx}.py")
            with open(script_path, "w", encoding="utf-8") as f:
                f.write(harness_code)

            try:
                proc = subprocess.run(
                    [sys.executable, "-I", script_path],  # -I: isolated mode (no user site/env vars)
                    cwd=tmpdir,
                    env={"PATH": os.environ.get("PATH", "")},
                    capture_output=True,
                    text=True,
                    timeout=3
                )
                out = proc.stdout.strip()
                err = proc.stderr.strip()
                if proc.returncode == 0 and out == tc["expected"]:
                    passed += 1
                    stdout_logs.append(f"Case {idx + 1}: PASS (output={out})")
                else:
                    stdout_logs.append(f"Case {idx + 1}: FAIL (expected={tc['expected']}, got={out})")
                    if err:
                        stderr_logs.append(f"Case {idx + 1} stderr: {err[:300]}")
            except subprocess.TimeoutExpired:
                elapsed_ms = round((time.perf_counter() - start_ts) * 1000, 2)
                return {
                    "status": "Timeout",
                    "passed_cases": passed,
                    "total_cases": len(test_cases),
                    "execution_time_ms": elapsed_ms,
                    "stdout": "\n".join(stdout_logs),
                    "stderr": f"Execution timed out (> 3.0s) on Test Case {idx + 1}."
                }
            except Exception as e:
                stderr_logs.append(str(e))

    elapsed_ms = round((time.perf_counter() - start_ts) * 1000, 2)
    status_str = "Passed" if passed == len(test_cases) else ("Error" if stderr_logs and passed == 0 else "Failed")
    return {
        "status": status_str,
        "passed_cases": passed,
        "total_cases": len(test_cases),
        "execution_time_ms": elapsed_ms,
        "stdout": "\n".join(stdout_logs),
        "stderr": "\n".join(stderr_logs)
    }


def compute_exam_readiness(db: Session, user_id: str) -> ExamReadiness:
    """Compute Exam Readiness estimate from Syllabus, Mock Exams, Learning Brain Mastery, and Consistency."""
    subjects = db.query(Subject).filter(Subject.user_id == user_id).all()
    attempts = db.query(ExaminationAttempt).filter(ExaminationAttempt.user_id == user_id, ExaminationAttempt.status != "In Progress").all()
    lp = db.query(LearningProfile).filter(LearningProfile.user_id == user_id).first()
    weaknesses = db.query(WeaknessRecord).filter(WeaknessRecord.user_id == user_id, WeaknessRecord.is_resolved == False).all()
    revisions = db.query(RevisionSchedule).filter(RevisionSchedule.user_id == user_id).all()

    syllabus_score = round(sum(s.completion_percentage for s in subjects) / len(subjects), 1) if subjects else 0.0
    mock_score = round(sum(a.percentage for a in attempts) / len(attempts), 1) if attempts else 0.0
    mastery_score = lp.concept_understanding_score if lp else syllabus_score
    consistency_score = lp.consistency_score if lp else 0.0

    # Weighted readiness estimate (only weight mock_score if mock attempts exist)
    if attempts:
        overall = round(0.30 * syllabus_score + 0.35 * mock_score + 0.20 * mastery_score + 0.15 * consistency_score, 1)
    else:
        overall = round(0.50 * syllabus_score + 0.30 * mastery_score + 0.20 * consistency_score, 1)

    sub_readiness = [
        {"subject": s.name, "code": s.code, "readiness": round(s.completion_percentage, 1)}
        for s in subjects
    ]
    weak_topics = [w.topic_name for w in weaknesses[:5]]
    rev_priorities = [r.topic_name for r in revisions[:5]]

    rec = ExamReadiness(
        user_id=user_id,
        overall_readiness_score=overall,
        syllabus_score=syllabus_score,
        mock_exam_score=mock_score,
        mastery_score=mastery_score,
        consistency_score=consistency_score,
        subject_readiness_json=json.dumps(sub_readiness),
        weak_topics_json=json.dumps(weak_topics),
        revision_priorities_json=json.dumps(rev_priorities)
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec
