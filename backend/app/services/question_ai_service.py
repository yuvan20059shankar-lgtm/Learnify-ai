"""
Learnify AI - Real AI Question Generator & Intelligent Answer Evaluation Service
Supports all 10 question types, 5 difficulty levels, education-level adaptation, and transparent evaluation.
Never generates fake hardcoded demonstration questions.
"""
import json
import re
from typing import Any, Dict, List, Optional
from app.services.ai.ai_manager import execute_chat_with_fallback

SUPPORTED_QUESTION_TYPES = [
    "MCQ",
    "True or False",
    "Fill in the blanks",
    "Short Answer",
    "Long Answer",
    "Descriptive",
    "Match the Following",
    "Numerical",
    "Programming",
    "Conceptual",
]

SUPPORTED_DIFFICULTIES = ["Beginner", "Easy", "Intermediate", "Advanced", "Expert"]

EXTRA_QUESTION_TYPES = ["Case-Based", "Assertion and Reason"]
ALL_QUESTION_TYPES = SUPPORTED_QUESTION_TYPES + EXTRA_QUESTION_TYPES

DIFFICULTY_ALIASES = {
    "Medium": "Intermediate",
    "Hard": "Advanced",
}

AUTO_OBJECTIVE_TYPES = {"MCQ", "True or False", "Fill in the blanks", "Assertion and Reason"}


def _extract_json_array(raw_text: str) -> List[Dict[str, Any]]:
    cleaned = (raw_text or "").strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
    if fence:
        cleaned = fence.group(1).strip()
    start = cleaned.find("[")
    end = cleaned.rfind("]")
    if start != -1 and end != -1 and end > start:
        cleaned = cleaned[start : end + 1]
    parsed = json.loads(cleaned)
    if not isinstance(parsed, list):
        raise ValueError("Expected a JSON array of questions.")
    return parsed


def generate_ai_questions(
    subject: str,
    topic: str,
    question_type: str = "MCQ",
    difficulty: str = "Intermediate",
    count: int = 5,
    education_level: str = "High School",
    chapter: Optional[str] = None,
    source_context: Optional[str] = None,
    weak_topics: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Generate real questions using the configured AI provider."""
    qtype = question_type if question_type in ALL_QUESTION_TYPES else "MCQ"
    mapped_diff = DIFFICULTY_ALIASES.get(difficulty, difficulty)
    diff = mapped_diff if mapped_diff in SUPPORTED_DIFFICULTIES else "Intermediate"

    type_guidance = ""
    if qtype == "Assertion and Reason":
        type_guidance = (
            '- For "Assertion and Reason", format question_text with "Assertion (A): ... Reason (R): ..." '
            'and set options to ["Both A and R are true, and R is the correct explanation of A", '
            '"Both A and R are true, but R is not the correct explanation of A", '
            '"A is true, but R is false", "A is false, but R is true"].\n'
        )
    elif qtype == "Case-Based":
        type_guidance = (
            '- For "Case-Based", include a concise real-world scenario or case passage inside question_text '
            'followed by the specific question, and provide 4 options if objective or [] if analytical.\n'
        )

    system_prompt = f"""You are Learnify AI, an expert assessment designer for a {education_level} student.
Generate exactly {count} high-quality '{qtype}' questions at '{diff}' difficulty.
Return ONLY a valid JSON array (no markdown outside the JSON) where each item is an object with:
- "question_type": "{qtype}"
- "difficulty": "{diff}"
- "topic": "{topic}"
- "question_text": string
- "options": array of 4 strings for MCQ/Assertion and Reason, ["True", "False"] for True or False, or [] for other types
- "hint": short helpful hint string
- "correct_answer": string (exact option text for MCQ/True or False/Assertion and Reason; expected answer/key points for others)
- "explanation": clear step-by-step explanation appropriate for {education_level}
{type_guidance}"""

    prompt = f"Subject: {subject}\nTopic: {topic}\n"
    if chapter:
        prompt += f"Chapter: {chapter}\n"
    if weak_topics:
        prompt += f"Student Weak Areas to reinforce: {', '.join(weak_topics[:5])}\n"
    if source_context:
        prompt += f"\nReference Material (ground questions in this content):\n{source_context[:6000]}\n"
    prompt += "\nOutput the JSON array now."

    res = execute_chat_with_fallback(
        system_prompt=system_prompt,
        history=[{"role": "user", "content": prompt}],
    )
    if res.get("is_error"):
        return {"is_error": True, "error": res.get("content", "AI provider unavailable."), "questions": []}

    try:
        items = _extract_json_array(res["content"])
        normalized = []
        for it in items[:count]:
            normalized.append({
                "question_type": it.get("question_type", qtype),
                "difficulty": it.get("difficulty", diff),
                "topic": it.get("topic", topic),
                "question_text": str(it.get("question_text", "")).strip(),
                "options": it.get("options") if isinstance(it.get("options"), list) else [],
                "hint": str(it.get("hint", "")),
                "correct_answer": str(it.get("correct_answer", "")).strip(),
                "explanation": str(it.get("explanation", "")).strip(),
            })
        return {"is_error": False, "questions": [q for q in normalized if q["question_text"]]}
    except Exception as exc:
        return {"is_error": True, "error": f"Failed to parse AI question output: {exc}", "questions": []}


def _normalize_text(val: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", "", (val or "").lower())).strip()


def evaluate_quiz_answers(
    questions: List[Dict[str, Any]],
    student_answers: Dict[str, str],
    marks_per_question: float = 1.0,
    education_level: str = "High School",
) -> Dict[str, Any]:
    """
    Evaluate quiz answers:
    - MCQ, True or False, Fill in the blanks: deterministic normalized auto-scoring.
    - Subjective/Programming/Numerical: AI-assisted transparent rubric evaluation (never claims one exact wording),
      with safe keyword-overlap fallback only if AI evaluation fails.
    """
    evaluations: List[Dict[str, Any]] = []
    total_score = 0.0
    total_possible = round(len(questions) * marks_per_question, 2)
    correct_count = 0
    weak_topics: List[str] = []

    for idx, q in enumerate(questions):
        qid = str(q.get("id", idx))
        qtype = q.get("question_type", "MCQ")
        expected = str(q.get("correct_answer", ""))
        student_ans = str(student_answers.get(qid, "")).strip()

        if not student_ans:
            evaluations.append({
                "question_id": qid,
                "question_text": q.get("question_text", ""),
                "question_type": qtype,
                "student_answer": "",
                "correct_answer": expected,
                "marks_obtained": 0.0,
                "max_marks": marks_per_question,
                "is_correct": False,
                "explanation": q.get("explanation", ""),
                "improvement_tip": "Attempt this question using the hint or review the topic notes.",
                "topic": q.get("topic", ""),
            })
            if q.get("topic"):
                weak_topics.append(q["topic"])
            continue

        if qtype in AUTO_OBJECTIVE_TYPES:
            is_ok = _normalize_text(student_ans) == _normalize_text(expected)
            marks = marks_per_question if is_ok else 0.0
            tip = "Great job!" if is_ok else f"Review {q.get('topic', 'this concept')} and check the explanation."
        else:
            # AI-assisted transparent evaluation for subjective/programming/numerical answers
            eval_prompt = (
                f"Evaluate a {education_level} student's {qtype} answer fairly (partial credit allowed; "
                f"do NOT require exact wording). Max marks: {marks_per_question}.\n"
                f"Question: {q.get('question_text')}\n"
                f"Reference Key Points: {expected}\n"
                f"Student Answer: {student_ans}\n"
                'Return ONLY JSON: {"marks_obtained": number, "is_correct": boolean, "feedback": string}'
            )
            ai_res = execute_chat_with_fallback(
                system_prompt="You are a fair academic grader. Return valid JSON only.",
                history=[{"role": "user", "content": eval_prompt}],
            )
            marks = 0.0
            is_ok = False
            tip = ""
            if not ai_res.get("is_error"):
                try:
                    raw = ai_res["content"]
                    m_obj = json.loads(raw[raw.find("{") : raw.rfind("}") + 1])
                    marks = max(0.0, min(marks_per_question, float(m_obj.get("marks_obtained", 0.0))))
                    is_ok = bool(m_obj.get("is_correct", marks >= 0.6 * marks_per_question))
                    tip = str(m_obj.get("feedback", ""))
                except Exception:
                    pass
            if not tip:
                # Transparent concept-coverage fallback
                exp_terms = set(_normalize_text(expected).split())
                ans_terms = set(_normalize_text(student_ans).split())
                overlap = len(exp_terms & ans_terms) / max(1, len(exp_terms))
                marks = round(marks_per_question * min(1.0, overlap * 1.4), 2)
                is_ok = marks >= 0.6 * marks_per_question
                tip = "Evaluated by key-concept coverage."

        total_score += marks
        if is_ok:
            correct_count += 1
        elif q.get("topic"):
            weak_topics.append(q["topic"])

        evaluations.append({
            "question_id": qid,
            "question_text": q.get("question_text", ""),
            "question_type": qtype,
            "student_answer": student_ans,
            "correct_answer": expected,
            "marks_obtained": round(marks, 2),
            "max_marks": marks_per_question,
            "is_correct": is_ok,
            "explanation": q.get("explanation", ""),
            "improvement_tip": tip,
            "topic": q.get("topic", ""),
        })

    accuracy = round((total_score / total_possible) * 100.0, 1) if total_possible > 0 else 0.0
    unanswered_count = sum(1 for e in evaluations if not e["student_answer"])
    incorrect_count = max(0, len(questions) - correct_count - unanswered_count)
    return {
        "score": round(total_score, 2),
        "total_marks": total_possible,
        "accuracy_percent": accuracy,
        "correct_count": correct_count,
        "incorrect_count": incorrect_count,
        "unanswered_count": unanswered_count,
        "total_questions": len(questions),
        "suggested_revision_topics": sorted(set(weak_topics)),
        "evaluations": evaluations,
    }


def improve_ai_question(
    question_text: str,
    correct_answer: str,
    explanation: str,
    action: str,
    question_type: str = "MCQ",
    difficulty: str = "Intermediate",
    education_level: str = "High School",
    topic: str = "",
) -> Dict[str, Any]:
    """Perform AI-powered improvements on an existing question: explain, step_by_step, similar, harder, easier."""
    if action in {"explain", "step_by_step"}:
        style = (
            "Provide a clear, numbered step-by-step solution."
            if action == "step_by_step"
            else "Explain why the answer is correct and why common mistakes happen."
        )
        res = execute_chat_with_fallback(
            system_prompt=f"You are Learnify AI helping a {education_level} student master {topic or 'this topic'}.",
            history=[{
                "role": "user",
                "content": f"{style}\n\nQuestion: {question_text}\nCorrect Answer: {correct_answer}\nExisting Note: {explanation}",
            }],
        )
        if res.get("is_error"):
            return {"is_error": True, "error": res.get("content", "AI provider unavailable.")}
        return {"is_error": False, "action": action, "content": res["content"]}

    target_diff = difficulty
    if action == "harder":
        idx = SUPPORTED_DIFFICULTIES.index(difficulty) if difficulty in SUPPORTED_DIFFICULTIES else 2
        target_diff = SUPPORTED_DIFFICULTIES[min(len(SUPPORTED_DIFFICULTIES) - 1, idx + 1)]
    elif action == "easier":
        idx = SUPPORTED_DIFFICULTIES.index(difficulty) if difficulty in SUPPORTED_DIFFICULTIES else 2
        target_diff = SUPPORTED_DIFFICULTIES[max(0, idx - 1)]

    instruction = (
        f"Create 1 new similar '{question_type}' question on the same concept."
        if action == "similar"
        else f"Rewrite this '{question_type}' question at '{target_diff}' difficulty."
    )
    gen = generate_ai_questions(
        subject=topic or "General Studies",
        topic=topic or "Practice",
        question_type=question_type,
        difficulty=target_diff,
        count=1,
        education_level=education_level,
        source_context=f"Reference Question: {question_text}\nReference Answer: {correct_answer}",
    )
    if gen.get("is_error") or not gen.get("questions"):
        return {"is_error": True, "error": gen.get("error", f"Failed to {instruction}")}
    return {"is_error": False, "action": action, "question": gen["questions"][0]}
