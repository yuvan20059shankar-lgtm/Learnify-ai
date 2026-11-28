"""
Learnify AI 2.0 - Phase 7: AI Examination Centre, Rubric Evaluator, Viva, Paper Analyzer & Coding Sandbox Tests
"""
import uuid
import io
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


@pytest.fixture
def student_headers():
    email = f"phase7_{uuid.uuid4().hex[:8]}@learnify.ai"
    client.post("/api/v1/auth/register", json={
        "email": email,
        "password": "Password123!",
        "full_name": "Phase7 Student",
        "role": "student"
    })
    resp = client.post("/api/v1/auth/login", json={
        "email": email,
        "password": "Password123!"
    })
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture
def other_headers():
    email = f"other7_{uuid.uuid4().hex[:8]}@learnify.ai"
    client.post("/api/v1/auth/register", json={
        "email": email,
        "password": "Password123!",
        "full_name": "Other Student",
        "role": "student"
    })
    resp = client.post("/api/v1/auth/login", json={
        "email": email,
        "password": "Password123!"
    })
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_exam_generation_autosave_submit_and_isolation(student_headers, other_headers):
    """Test question paper generation, mock exam start, autosave, deterministic MCQ scoring, and tenant isolation."""
    # 1. Generate exam
    gen = client.post("/api/v1/exams/generate", json={
        "subject_name": "Algorithms",
        "semester": 4,
        "unit": "Unit 2",
        "topics": ["Divide and Conquer"],
        "duration_minutes": 45,
        "total_marks": 30.0,
        "question_types": ["MCQ", "True or False", "Numerical", "Short Answer"],
        "difficulty": "Adaptive"
    }, headers=student_headers)
    assert gen.status_code == 201
    exam = gen.json()
    exam_id = exam["id"]
    questions = exam["questions"]
    assert len(questions) == 4

    # 2. Tenant isolation: other user cannot read exam
    iso = client.get(f"/api/v1/exams/{exam_id}", headers=other_headers)
    assert iso.status_code == 404

    # 3. Start attempt
    start = client.post(f"/api/v1/exams/{exam_id}/start", headers=student_headers)
    assert start.status_code == 201
    attempt_id = start.json()["attempt_id"]

    # 4. Autosave first question
    mcq_q = next(q for q in questions if q["question_type"] == "MCQ")
    tf_q = next(q for q in questions if q["question_type"] == "True or False")
    num_q = next(q for q in questions if q["question_type"] == "Numerical")
    short_q = next(q for q in questions if q["question_type"] == "Short Answer")

    auto = client.post(f"/api/v1/exams/{exam_id}/autosave", params={"attempt_id": attempt_id}, json={
        "question_id": mcq_q["id"],
        "answer_text": "Invariant preservation with bounded complexity",
        "is_marked_for_review": True
    }, headers=student_headers)
    assert auto.status_code == 200

    # 5. Submit exam with deterministic + descriptive answers
    submit = client.post(f"/api/v1/exams/{exam_id}/submit", json={
        "attempt_id": attempt_id,
        "time_spent_seconds": 600,
        "answers": [
            {"question_id": mcq_q["id"], "answer_text": "Invariant preservation with bounded complexity"},
            {"question_id": tf_q["id"], "answer_text": "True"},
            {"question_id": num_q["id"], "answer_text": "10"},
            {"question_id": short_q["id"], "answer_text": "Divide and conquer splits the problem into subproblems, for example MergeSort achieves O(n log n) complexity while preserving invariants."}
        ]
    }, headers=student_headers)
    assert submit.status_code == 200
    assert submit.json()["percentage"] > 70.0

    # 6. Fetch results
    res = client.get(f"/api/v1/exams/{exam_id}/results", headers=student_headers)
    assert res.status_code == 200
    assert len(res.json()["attempts"]) == 1


def test_descriptive_evaluator_question_bank_and_viva(student_headers):
    """Test descriptive answer evaluator (marked as AI estimate), question bank, and adaptive Viva."""
    # 1. Descriptive evaluator
    ev = client.post("/api/v1/exams/evaluate-answer", json={
        "question_text": "Explain Dijkstra's shortest path algorithm.",
        "student_answer": "Dijkstra uses a priority queue to greedily relax edges, for example finding shortest paths in O((V+E) log V) with non-negative weights.",
        "model_answer": "Dijkstra uses a min-heap priority queue to greedily relax non-negative edges in O((V+E) log V).",
        "max_marks": 10.0,
        "rubric_keywords": ["priority", "greedy", "relax", "non-negative", "complexity"]
    }, headers=student_headers)
    assert ev.status_code == 200
    assert ev.json()["is_ai_estimate"] is True
    assert "not an official university grade" in ev.json()["disclaimer"]
    assert ev.json()["marks_obtained"] > 0

    # 2. Question bank generation & search
    qb_gen = client.post("/api/v1/exams/generate-questions", json={
        "subject_name": "Operating Systems",
        "unit": "Unit 3",
        "topic": "Deadlock",
        "difficulty": "Medium",
        "question_types": ["MCQ", "Short Answer"]
    }, headers=student_headers)
    assert qb_gen.status_code == 201
    qb_list = client.get("/api/v1/exams/question-bank", params={"subject_name": "Operating Systems"}, headers=student_headers)
    assert qb_list.status_code == 200
    assert len(qb_list.json()) >= 2

    # 3. Viva Simulator (start + 4 answers -> Completed with final report)
    v_start = client.post("/api/v1/exams/viva/start", json={
        "subject_name": "Computer Networks",
        "topic": "TCP Congestion Control",
        "difficulty": "Medium"
    }, headers=student_headers)
    assert v_start.status_code == 201
    viva_id = v_start.json()["viva_session_id"]

    for i in range(4):
        v_ans = client.post("/api/v1/exams/viva/answer", json={
            "viva_session_id": viva_id,
            "answer_text": "TCP congestion control uses slow start, congestion avoidance, AIMD, and fast retransmit to prevent network collapse."
        }, headers=student_headers)
        assert v_ans.status_code == 200
    assert v_ans.json()["status"] == "Completed"
    assert v_ans.json()["final_report"] is not None


def test_paper_analyzer_coding_sandbox_and_readiness(student_headers):
    """Test previous paper analyzer, isolated Python coding sandbox, and Exam Readiness report."""
    # 1. Paper Analyzer
    paper_txt = (
        "Q1. Explain Finite Automata and DFA minimization. [10 Marks]\n"
        "Q2. State the Pumping Lemma for Regular Languages. [5 Marks]\n"
        "Q3. Design a Turing Machine for binary addition. [10 Marks]\n"
    )
    pa = client.post(
        "/api/v1/exams/analyze-paper",
        data={"subject_name": "Theory of Computation"},
        files={"file": ("toc_2025.txt", io.BytesIO(paper_txt.encode("utf-8")), "text/plain")},
        headers=student_headers
    )
    assert pa.status_code == 200
    assert len(pa.json()["extracted_questions"]) >= 2
    assert "do not guarantee" in pa.json()["disclaimer"]

    # 2. Coding Sandbox (Passing Python solution)
    code_pass = client.post("/api/v1/exams/coding/submit", json={
        "problem_title": "Two Sum",
        "language": "python",
        "source_code": (
            "def solve(nums, target):\n"
            "    seen = {}\n"
            "    for i, x in enumerate(nums):\n"
            "        if target - x in seen:\n"
            "            return [seen[target - x], i]\n"
            "        seen[x] = i\n"
            "    return []\n"
        )
    }, headers=student_headers)
    assert code_pass.status_code == 200
    assert code_pass.json()["status"] == "Passed"
    assert code_pass.json()["passed_cases"] == code_pass.json()["total_cases"]

    # 3. Exam Readiness
    ready = client.get("/api/v1/exams/readiness", headers=student_headers)
    assert ready.status_code == 200
    assert "estimate" in ready.json()["disclaimer"].lower()
