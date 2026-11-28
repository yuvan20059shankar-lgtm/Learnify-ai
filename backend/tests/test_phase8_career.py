"""
Learnify AI 2.0 - Phase 8: AI Career, Resume PDF, ATS, Roadmap, Interview, GitHub & Readiness Tests
"""
import uuid
import io
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


@pytest.fixture
def student_headers():
    email = f"phase8_{uuid.uuid4().hex[:8]}@learnify.ai"
    client.post("/api/v1/auth/register", json={
        "email": email,
        "password": "Password123!",
        "full_name": "Phase8 Student",
        "role": "student"
    })
    resp = client.post("/api/v1/auth/login", json={
        "email": email,
        "password": "Password123!"
    })
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_resume_create_pdf_export_analyze_and_ats(student_headers):
    """Test resume creation, PyMuPDF PDF export, uploaded resume analysis, and ATS check."""
    # 1. Create resume
    res = client.post("/api/v1/resume/create", json={
        "title": "AI/ML Resume",
        "template_name": "Modern ATS",
        "full_name": "Alex Scholar",
        "email": "alex@learnify.ai",
        "summary": "Computer Science undergraduate building FastAPI and Scikit-learn applications.",
        "education": ["B.Tech CSE - 8.8 CGPA"],
        "skills": ["Python", "FastAPI", "PostgreSQL", "Scikit-learn", "Docker"],
        "projects": ["Learnify AI 2.0"]
    }, headers=student_headers)
    assert res.status_code == 201
    resume_id = res.json()["id"]
    assert res.json()["completion_score"] > 60.0

    # 2. Export PDF
    pdf_resp = client.get(f"/api/v1/resume/{resume_id}/export-pdf", headers=student_headers)
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content[:4] == b"%PDF"

    # 3. Upload & analyze resume
    txt_resume = (
        "Alex Scholar\nEducation: B.Tech CSE\nSkills: Python, FastAPI, SQL, Docker, Git\n"
        "Projects: Built a RAG PDF assistant and ML predictor.\nExperience: Software Intern."
    )
    an_resp = client.post(
        "/api/v1/resume/analyze",
        files={"file": ("resume.txt", io.BytesIO(txt_resume.encode("utf-8")), "text/plain")},
        headers=student_headers
    )
    assert an_resp.status_code == 200
    assert "python" in an_resp.json()["detected_skills"]

    # 4. ATS Check
    ats = client.post("/api/v1/resume/ats-check", json={
        "resume_text": txt_resume,
        "job_description": "Looking for Software Engineer intern with Python, FastAPI, SQL, Docker, and Kubernetes skills.",
        "job_title": "Backend Intern"
    }, headers=student_headers)
    assert ats.status_code == 200
    assert "estimated_compatibility_score" in ats.json()
    assert "does not reproduce proprietary" in ats.json()["disclaimer"]


def test_career_roadmap_skill_gaps_and_projects(student_headers):
    """Test career roadmap generation, skill gap analysis, and project recommendations."""
    rm = client.post("/api/v1/career/roadmap/generate", json={"target_role": "AI/ML Engineer"}, headers=student_headers)
    assert rm.status_code == 201
    assert len(rm.json()["skills"]) >= 5

    gaps = client.post("/api/v1/career/skills/analyze", json={"target_role": "AI/ML Engineer"}, headers=student_headers)
    assert gaps.status_code == 200
    assert len(gaps.json()["skill_gaps"]) >= 1

    projs = client.post("/api/v1/career/projects/recommend", json={"target_role": "AI/ML Engineer"}, headers=student_headers)
    assert projs.status_code == 200
    assert len(projs.json()) >= 1


def test_mock_interview_github_jobs_and_readiness(student_headers):
    """Test mock interview, GitHub analyzer (graceful handling), job analyzer, and placement readiness."""
    # 1. Mock Interview
    iv_start = client.post("/api/v1/interview/start", json={
        "mode": "Technical",
        "target_role": "Full-Stack Developer"
    }, headers=student_headers)
    assert iv_start.status_code == 201
    iv_id = iv_start.json()["interview_id"]

    iv_ans = client.post("/api/v1/interview/answer", json={
        "interview_id": iv_id,
        "answer_text": "First, I structure REST APIs cleanly with FastAPI and PostgreSQL, because clear schemas prevent runtime errors. For example, indexing foreign keys improves query latency."
    }, headers=student_headers)
    assert iv_ans.status_code == 200
    assert iv_ans.json()["evaluation"]["is_practice_feedback"] is True

    hist = client.get("/api/v1/interview/history", headers=student_headers)
    assert hist.status_code == 200
    assert len(hist.json()) >= 1

    # 2. GitHub Analyzer (handles online or rate-limited/offline cleanly)
    gh = client.post("/api/v1/github/analyze", json={"github_url": "https://github.com/octocat"}, headers=student_headers)
    assert gh.status_code == 200
    assert gh.json()["github_username"] == "octocat"

    # 3. Job Description Analyzer
    job = client.post("/api/v1/jobs/analyze", json={
        "job_title": "Full-Stack Engineer",
        "job_description": "Required skills: TypeScript, React, Next.js, Python, FastAPI, PostgreSQL. Bachelor's degree in CS."
    }, headers=student_headers)
    assert job.status_code == 200
    assert len(job.json()["prep_activities"]) >= 1

    # 4. Placement Readiness
    ready = client.get("/api/v1/placement/readiness", headers=student_headers)
    assert ready.status_code == 200
    assert "does not guarantee employment" in ready.json()["disclaimer"]
