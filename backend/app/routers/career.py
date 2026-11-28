"""
Learnify AI 2.0 - Phase 8: AI Career & Placement Intelligence Routers
"""
import os
import json
import shutil
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.routers.auth import get_current_user
from app.models.user import User
from app.models.career import (
    Resume,
    ResumeVersion,
    CareerRoadmap,
    SkillGap,
    MockInterview,
    ProjectRecommendation,
    JobDescription
)
from app.schemas.career import (
    CareerRoleRequest,
    ResumeCreateRequest,
    ATSCheckRequest,
    InterviewStartRequest,
    InterviewAnswerRequest,
    GitHubAnalyzeRequest,
    JobAnalyzeRequest
)
from app.services.career_service import (
    calculate_resume_completion,
    export_resume_to_pdf_bytes,
    analyze_uploaded_resume,
    analyze_ats_and_job_description,
    generate_career_roadmap_and_gaps,
    start_mock_interview,
    evaluate_interview_response,
    analyze_github_profile,
    compute_placement_readiness
)
from app.services.document_service import UPLOAD_DIR

career_router = APIRouter(prefix="/career", tags=["AI Career Roadmap & Skills"])
resume_router = APIRouter(prefix="/resume", tags=["AI Resume Builder & ATS"])
interview_router = APIRouter(prefix="/interview", tags=["AI Mock Interview"])
github_router = APIRouter(prefix="/github", tags=["GitHub Portfolio Analyzer"])
jobs_router = APIRouter(prefix="/jobs", tags=["Job Description Analyzer"])
placement_router = APIRouter(prefix="/placement", tags=["Placement Readiness"])


# ==================== 1. CAREER ROADMAP, SKILLS & PROJECTS ====================
@career_router.post("/roadmap/generate", status_code=status.HTTP_201_CREATED)
def generate_roadmap(
    data: CareerRoleRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    res = generate_career_roadmap_and_gaps(db, current_user.id, data.target_role)
    rm = res["roadmap"]
    return {
        "id": rm.id,
        "target_role": rm.target_role,
        "skills": json.loads(rm.skills_json or "[]"),
        "resources": json.loads(rm.resources_json or "[]"),
        "projects": json.loads(rm.projects_json or "[]"),
        "certifications": json.loads(rm.certifications_json or "[]"),
        "milestones": json.loads(rm.milestones_json or "[]"),
        "completion_percentage": rm.completion_percentage
    }


@career_router.get("/roadmap")
def get_roadmaps(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    rms = db.query(CareerRoadmap).filter(CareerRoadmap.user_id == current_user.id).order_by(CareerRoadmap.created_at.desc()).all()
    return [
        {
            "id": rm.id,
            "target_role": rm.target_role,
            "skills": json.loads(rm.skills_json or "[]"),
            "resources": json.loads(rm.resources_json or "[]"),
            "projects": json.loads(rm.projects_json or "[]"),
            "certifications": json.loads(rm.certifications_json or "[]"),
            "milestones": json.loads(rm.milestones_json or "[]"),
            "completion_percentage": rm.completion_percentage,
            "created_at": rm.created_at
        }
        for rm in rms
    ]


@career_router.post("/skills/analyze")
def analyze_skill_gaps(
    data: CareerRoleRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    res = generate_career_roadmap_and_gaps(db, current_user.id, data.target_role)
    return {
        "target_role": data.target_role,
        "skill_gaps": [
            {
                "id": g.id,
                "missing_skill": g.missing_skill,
                "priority": g.priority,
                "current_level": g.current_level,
                "required_level": g.required_level,
                "recommended_action": g.recommended_action
            }
            for g in res["skill_gaps"]
        ]
    }


@career_router.post("/projects/recommend")
def recommend_projects(
    data: CareerRoleRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    res = generate_career_roadmap_and_gaps(db, current_user.id, data.target_role)
    return [
        {
            "id": p.id,
            "target_role": p.target_role,
            "title": p.title,
            "problem_statement": p.problem_statement,
            "tech_stack": json.loads(p.tech_stack_json or "[]"),
            "required_skills": json.loads(p.required_skills_json or "[]"),
            "roadmap_steps": json.loads(p.roadmap_steps_json or "[]"),
            "expected_outcome": p.expected_outcome,
            "difficulty": p.difficulty
        }
        for p in res["projects"]
    ]


# ==================== 2. RESUME BUILDER, ANALYZER & ATS ====================
@resume_router.post("/create", status_code=status.HTTP_201_CREATED)
def create_resume(
    data: ResumeCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    comp = calculate_resume_completion(data.model_dump())
    resume = Resume(
        user_id=current_user.id,
        title=data.title,
        template_name=data.template_name,
        full_name=data.full_name,
        email=data.email,
        phone=data.phone,
        location=data.location,
        summary=data.summary,
        education_json=json.dumps(data.education),
        skills_json=json.dumps(data.skills),
        projects_json=json.dumps(data.projects),
        experience_json=json.dumps(data.experience),
        certifications_json=json.dumps(data.certifications),
        achievements_json=json.dumps(data.achievements),
        languages_json=json.dumps(data.languages),
        completion_score=comp
    )
    db.add(resume)
    db.flush()
    db.add(ResumeVersion(
        resume_id=resume.id,
        version_number=1,
        snapshot_json=json.dumps(data.model_dump()),
        note="Initial creation"
    ))
    db.commit()
    db.refresh(resume)
    return {
        "id": resume.id,
        "title": resume.title,
        "template_name": resume.template_name,
        "full_name": resume.full_name,
        "completion_score": resume.completion_score,
        "skills": json.loads(resume.skills_json or "[]")
    }


@resume_router.get("")
def list_resumes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resumes = db.query(Resume).filter(Resume.user_id == current_user.id).order_by(Resume.updated_at.desc()).all()
    return [
        {
            "id": r.id,
            "title": r.title,
            "template_name": r.template_name,
            "full_name": r.full_name,
            "email": r.email,
            "summary": r.summary,
            "skills": json.loads(r.skills_json or "[]"),
            "completion_score": r.completion_score,
            "versions_count": len(r.versions),
            "updated_at": r.updated_at
        }
        for r in resumes
    ]


@resume_router.get("/{resume_id}/export-pdf")
def export_resume_pdf(
    resume_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    pdf_bytes = export_resume_to_pdf_bytes(resume)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={resume.full_name.replace(' ', '_')}_Resume.pdf"}
    )


@resume_router.post("/analyze")
async def analyze_resume_upload(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in (".pdf", ".docx", ".doc", ".txt"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only PDF, DOCX, and TXT resumes are supported.")
    user_dir = os.path.join(UPLOAD_DIR, current_user.id, "resumes")
    os.makedirs(user_dir, exist_ok=True)
    path = os.path.join(user_dir, f"{int(datetime.now().timestamp())}_{file.filename}")
    with open(path, "wb") as buf:
        shutil.copyfileobj(file.file, buf)
    return analyze_uploaded_resume(path, ext)


@resume_router.post("/ats-check")
def check_ats_compatibility(
    data: ATSCheckRequest,
    current_user: User = Depends(get_current_user)
):
    return analyze_ats_and_job_description(data.resume_text, data.job_description, data.job_title)


# ==================== 3. AI MOCK INTERVIEW ====================
@interview_router.post("/start", status_code=status.HTTP_201_CREATED)
def interview_start(
    data: InterviewStartRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    iv = start_mock_interview(db, current_user.id, data.mode, data.target_role)
    return {
        "interview_id": iv.id,
        "mode": iv.mode,
        "target_role": iv.target_role,
        "status": iv.status,
        "questions": [{"id": q.id, "question_order": q.question_order, "question_text": q.question_text} for q in iv.questions]
    }


@interview_router.post("/answer")
def interview_answer(
    data: InterviewAnswerRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    iv = db.query(MockInterview).filter(MockInterview.id == data.interview_id, MockInterview.user_id == current_user.id).first()
    if not iv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mock interview not found.")
    if iv.status == "Completed":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Mock interview already completed.")
    return evaluate_interview_response(db, iv, data.answer_text)


@interview_router.get("/history")
def interview_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    ivs = db.query(MockInterview).filter(MockInterview.user_id == current_user.id).order_by(MockInterview.created_at.desc()).all()
    return [
        {
            "id": iv.id,
            "mode": iv.mode,
            "target_role": iv.target_role,
            "status": iv.status,
            "average_score": iv.average_score,
            "feedback_summary": iv.feedback_summary,
            "created_at": iv.created_at
        }
        for iv in ivs
    ]


# ==================== 4. GITHUB, JOB ANALYZER & PLACEMENT READINESS ====================
@github_router.post("/analyze")
def github_analyze(
    data: GitHubAnalyzeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    rec = analyze_github_profile(db, current_user.id, data.github_url)
    return {
        "id": rec.id,
        "github_username": rec.github_username,
        "profile_url": rec.profile_url,
        "public_repos_count": rec.public_repos_count,
        "languages": json.loads(rec.languages_json or "{}"),
        "repos_summary": json.loads(rec.repos_summary_json or "[]"),
        "readme_quality_score": rec.readme_quality_score,
        "portfolio_completeness_score": rec.portfolio_completeness_score,
        "recommendations": json.loads(rec.recommendations_json or "[]"),
        "api_status": rec.api_status
    }


@jobs_router.post("/analyze")
def analyze_job_description(
    data: JobAnalyzeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resume = db.query(Resume).filter(Resume.user_id == current_user.id).order_by(Resume.updated_at.desc()).first()
    res_text = " ".join(json.loads(resume.skills_json or "[]")) + " " + (resume.summary or "") if resume else ""
    ats = analyze_ats_and_job_description(res_text, data.job_description, data.job_title)

    prep = [f"Practice '{sk}' via Learnify AI Tutor and Coding Prep." for sk in ats["missing_skills"][:4]]
    if not prep:
        prep = ["Take a Technical Mock Interview for this role."]

    jd = JobDescription(
        user_id=current_user.id,
        job_title=data.job_title,
        raw_text=data.job_description,
        required_skills_json=json.dumps(ats["required_skills"]),
        preferred_skills_json=json.dumps(ats["matching_skills"]),
        experience_req=ats["experience_requirement_detected"],
        education_req="Bachelor's / B.Tech" if ats["education_match"] else "Check JD Education Criteria",
        student_match_score=ats["estimated_compatibility_score"],
        prep_activities_json=json.dumps(prep)
    )
    db.add(jd)
    db.commit()
    return {
        **ats,
        "prep_activities": prep
    }


@placement_router.get("/readiness")
def get_placement_readiness(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    pr = compute_placement_readiness(db, current_user.id)
    return {
        "overall_score": pr.overall_score,
        "resume_score": pr.resume_score,
        "skill_score": pr.skill_score,
        "coding_score": pr.coding_score,
        "interview_score": pr.interview_score,
        "portfolio_score": pr.portfolio_score,
        "roadmap_score": pr.roadmap_score,
        "criteria_explanation": pr.criteria_explanation,
        "disclaimer": pr.disclaimer,
        "computed_at": pr.computed_at
    }


career_routers = [
    career_router,
    resume_router,
    interview_router,
    github_router,
    jobs_router,
    placement_router
]
