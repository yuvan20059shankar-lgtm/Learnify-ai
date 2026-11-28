"""
Learnify AI 2.0 - Phase 8: AI Career & Placement Intelligence Services
"""
import re
import json
import httpx
import fitz  # PyMuPDF
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from app.models.examination import CodingSubmission
from app.models.career import (
    Resume,
    CareerRoadmap,
    CareerSkill,
    SkillGap,
    MockInterview,
    InterviewQuestion,
    InterviewAnswer,
    ProjectRecommendation,
    GitHubAnalysis,
    JobDescription,
    PlacementReadiness
)
from app.services.document_service import extract_text_from_pdf, extract_text_from_docx, clean_text

COMMON_TECH_SKILLS = [
    "python", "java", "c++", "javascript", "typescript", "react", "next.js", "node.js",
    "fastapi", "django", "sql", "postgresql", "mongodb", "docker", "kubernetes", "aws",
    "azure", "git", "linux", "machine learning", "deep learning", "scikit-learn",
    "pandas", "numpy", "pytorch", "tensorflow", "data structures", "algorithms",
    "rest api", "graphql", "ci/cd", "cybersecurity", "networking", "system design"
]

CAREER_ROLE_CATALOG: Dict[str, Dict[str, Any]] = {
    "Software Developer": {
        "skills": ["Data Structures", "Algorithms", "Python", "Java", "SQL", "Git", "REST API", "System Design"],
        "certifications": ["AWS Certified Developer", "Oracle Java SE"],
        "projects": [
            {
                "title": "Distributed Task Queue & Rate Limiter",
                "problem_statement": "Build a fault-tolerant job scheduler with token-bucket rate limiting and retry queues.",
                "tech_stack": ["Python", "FastAPI", "PostgreSQL", "Docker"],
                "required_skills": ["Data Structures", "REST API", "SQL"],
                "roadmap": ["Design DB schema", "Implement token bucket", "Add worker retries", "Load test API"],
                "expected_outcome": "Production-ready backend service demonstrating concurrency and API design."
            }
        ]
    },
    "AI/ML Engineer": {
        "skills": ["Python", "Scikit-learn", "Pandas", "NumPy", "PyTorch", "Machine Learning", "SQL", "FastAPI"],
        "certifications": ["DeepLearning.AI ML Specialization", "AWS Machine Learning Specialty"],
        "projects": [
            {
                "title": "End-to-End Document RAG & Semantic Search Engine",
                "problem_statement": "Index multi-format academic PDFs and serve grounded Q&A with vector similarity.",
                "tech_stack": ["Python", "Scikit-learn", "PyMuPDF", "FastAPI"],
                "required_skills": ["Python", "Machine Learning", "FastAPI"],
                "roadmap": ["Build PDF extractor", "Implement chunking & embeddings", "Add cosine ranking", "Deploy API"],
                "expected_outcome": "Deployable RAG pipeline with citation accuracy."
            }
        ]
    },
    "Full-Stack Developer": {
        "skills": ["TypeScript", "React", "Next.js", "Node.js", "Python", "FastAPI", "PostgreSQL", "Docker"],
        "certifications": ["Meta Full-Stack Developer", "AWS Cloud Practitioner"],
        "projects": [
            {
                "title": "Real-Time Collaborative Study Workspace",
                "problem_statement": "Create a multi-tenant SaaS app with JWT auth, role-based access, and live analytics.",
                "tech_stack": ["Next.js", "TypeScript", "FastAPI", "PostgreSQL"],
                "required_skills": ["React", "TypeScript", "FastAPI", "PostgreSQL"],
                "roadmap": ["Design normalized schema", "Build REST APIs", "Create Next.js UI", "Write E2E tests"],
                "expected_outcome": "Full-stack portfolio centerpiece with automated tests."
            }
        ]
    },
    "Data Scientist": {
        "skills": ["Python", "Pandas", "NumPy", "Scikit-learn", "SQL", "Statistics", "Data Visualization"],
        "certifications": ["IBM Data Science Professional", "Google Advanced Data Analytics"],
        "projects": [
            {
                "title": "Student Outcome Forecasting & Cohort Clustering",
                "problem_statement": "Predict academic risk using chronological regression and K-Means clustering.",
                "tech_stack": ["Python", "Pandas", "Scikit-learn", "SQL"],
                "required_skills": ["Python", "Pandas", "Scikit-learn"],
                "roadmap": ["Clean historical data", "Engineer chronological features", "Evaluate MAE/RMSE", "Visualize clusters"],
                "expected_outcome": "Reproducible ML notebook and REST inference endpoint."
            }
        ]
    },
    "Data Analyst": {
        "skills": ["SQL", "Python", "Pandas", "Excel", "Data Visualization", "Statistics"],
        "certifications": ["Google Data Analytics", "Microsoft Power BI Data Analyst"],
        "projects": [
            {
                "title": "University Placement & Curriculum KPI Dashboard",
                "problem_statement": "Aggregate multi-semester outcomes into interactive cohort dashboards.",
                "tech_stack": ["SQL", "Python", "Pandas", "Recharts"],
                "required_skills": ["SQL", "Pandas", "Data Visualization"],
                "roadmap": ["Write SQL aggregations", "Clean missing values", "Build KPI charts", "Publish insights"],
                "expected_outcome": "Executive-ready analytics portfolio."
            }
        ]
    },
    "Cybersecurity Engineer": {
        "skills": ["Linux", "Networking", "Python", "Cryptography", "OWASP Top 10", "SIEM"],
        "certifications": ["CompTIA Security+", "CEH"],
        "projects": [
            {
                "title": "Automated API Vulnerability & JWT Audit Scanner",
                "problem_statement": "Scan REST endpoints for missing auth checks, weak CORS, and injection patterns.",
                "tech_stack": ["Python", "Linux", "Networking"],
                "required_skills": ["Python", "Networking", "OWASP Top 10"],
                "roadmap": ["Implement header checks", "Test JWT expiry", "Generate audit report"],
                "expected_outcome": "Security automation CLI tool."
            }
        ]
    },
    "Cloud Engineer": {
        "skills": ["AWS", "Docker", "Kubernetes", "Linux", "CI/CD", "Terraform", "Networking"],
        "certifications": ["AWS Solutions Architect Associate", "CKA"],
        "projects": [
            {
                "title": "Containerized Multi-Service Deployment Pipeline",
                "problem_statement": "Containerize Next.js + FastAPI + PostgreSQL with automated CI/CD health checks.",
                "tech_stack": ["Docker", "Kubernetes", "AWS", "CI/CD"],
                "required_skills": ["Docker", "Linux", "CI/CD"],
                "roadmap": ["Write Dockerfiles", "Configure compose/K8s", "Automate pytest in CI"],
                "expected_outcome": "Production-grade cloud deployment architecture."
            }
        ]
    }
}


def _match_role_template(target_role: str) -> Dict[str, Any]:
    for role_name, tpl in CAREER_ROLE_CATALOG.items():
        if role_name.lower() in target_role.lower() or target_role.lower() in role_name.lower():
            return tpl
    return CAREER_ROLE_CATALOG["Software Developer"]


def calculate_resume_completion(resume_dict: Dict[str, Any]) -> float:
    checks = [
        bool(resume_dict.get("full_name")),
        bool(resume_dict.get("email")),
        bool(resume_dict.get("summary")),
        len(resume_dict.get("education", [])) > 0,
        len(resume_dict.get("skills", [])) >= 3,
        len(resume_dict.get("projects", [])) > 0,
        len(resume_dict.get("experience", [])) > 0 or len(resume_dict.get("certifications", [])) > 0
    ]
    return round((sum(1 for c in checks if c) / len(checks)) * 100.0, 1)


def export_resume_to_pdf_bytes(resume: Resume) -> bytes:
    """Render an ATS-friendly PDF resume using PyMuPDF."""
    doc = fitz.open()
    page = doc.new_page()
    y = 48

    def write_line(text: str, size: int = 10, bold: bool = False, spacing: int = 15):
        nonlocal y, page
        if y > 780:
            page = doc.new_page()
            y = 48
        font = "helv"
        page.insert_text((48, y), text[:105], fontsize=size, fontname=font)
        y += spacing

    write_line(resume.full_name.upper(), size=16, spacing=20)
    contact = " | ".join([x for x in [resume.email, resume.phone, resume.location] if x])
    write_line(contact, size=9, spacing=18)

    if resume.summary:
        write_line("PROFESSIONAL SUMMARY", size=11, spacing=14)
        for chunk in [resume.summary[i:i+95] for i in range(0, len(resume.summary), 95)]:
            write_line(chunk, size=9, spacing=13)
        y += 6

    skills = json.loads(resume.skills_json or "[]")
    if skills:
        write_line("TECHNICAL SKILLS", size=11, spacing=14)
        skills_str = ", ".join(skills)
        for chunk in [skills_str[i:i+95] for i in range(0, len(skills_str), 95)]:
            write_line(chunk, size=9, spacing=13)
        y += 6

    for section_title, raw_json in [
        ("EDUCATION", resume.education_json),
        ("PROJECTS", resume.projects_json),
        ("EXPERIENCE", resume.experience_json),
        ("CERTIFICATIONS", resume.certifications_json)
    ]:
        items = json.loads(raw_json or "[]")
        if items:
            write_line(section_title, size=11, spacing=14)
            for item in items:
                line = item if isinstance(item, str) else " - ".join(str(v) for v in item.values() if v)
                write_line(f"• {line}", size=9, spacing=13)
            y += 6

    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def analyze_uploaded_resume(file_path: str, file_type: str) -> Dict[str, Any]:
    """Extract and analyze resume structure, skills, readability, and missing sections."""
    ft = file_type.lower().replace(".", "")
    if ft == "pdf":
        pages = extract_text_from_pdf(file_path)
        text = " ".join(p["text"] for p in pages)
    elif ft in ("docx", "doc"):
        pages = extract_text_from_docx(file_path)
        text = " ".join(p["text"] for p in pages)
    else:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            text = clean_text(f.read())

    t_lower = text.lower()
    detected_skills = [s for s in COMMON_TECH_SKILLS if s in t_lower]
    sections = {
        "education": any(k in t_lower for k in ["education", "b.tech", "bachelor", "university", "cgpa"]),
        "skills": any(k in t_lower for k in ["skills", "technologies", "languages"]),
        "projects": "project" in t_lower,
        "experience": any(k in t_lower for k in ["experience", "intern", "employment"]),
        "achievements": any(k in t_lower for k in ["achievement", "award", "hackathon", "certification"])
    }
    missing = [k.capitalize() for k, present in sections.items() if not present]
    word_count = len(text.split())

    suggestions = []
    if missing:
        suggestions.append(f"Add dedicated section(s): {', '.join(missing)}.")
    if len(detected_skills) < 5:
        suggestions.append("Include more concrete technical skills and tools relevant to your target role.")
    if word_count < 150:
        suggestions.append("Resume text appears brief; expand project impact with measurable metrics.")

    structure_score = round((sum(1 for v in sections.values() if v) / len(sections)) * 100.0, 1)
    return {
        "word_count": word_count,
        "detected_skills": detected_skills,
        "sections_present": sections,
        "missing_sections": missing,
        "structure_score": structure_score,
        "readability": "Good" if 150 <= word_count <= 900 else "Needs Length Adjustment",
        "suggestions": suggestions or ["Well-structured resume with clear technical skills and sections."],
        "extracted_text_preview": text[:400]
    }


def analyze_ats_and_job_description(resume_text: str, jd_text: str, job_title: str = "Target Role") -> Dict[str, Any]:
    """Compare resume text against job description using keyword extraction + TF-IDF cosine similarity."""
    jd_lower = jd_text.lower()
    res_lower = resume_text.lower()

    req_skills = [s for s in COMMON_TECH_SKILLS if s in jd_lower]
    if not req_skills:
        req_skills = ["python", "sql", "algorithms", "git"]

    matching = [s for s in req_skills if s in res_lower]
    missing = [s for s in req_skills if s not in res_lower]

    skill_match_pct = (len(matching) / max(1, len(req_skills))) * 100.0

    # TF-IDF similarity
    vec = TfidfVectorizer(stop_words="english")
    mat = vec.fit_transform([resume_text or "empty", jd_text or "empty"])
    tfidf_sim = float(cosine_similarity(mat[0:1], mat[1:2])[0][0]) * 100.0

    exp_match = any(k in jd_lower for k in ["intern", "0-2 years", "fresher", "entry"]) or ("experience" in res_lower)
    edu_match = any(k in res_lower for k in ["b.tech", "b.e", "bachelor", "computer science", "degree"])

    estimated_score = round(min(100.0, 0.60 * skill_match_pct + 0.40 * tfidf_sim), 1)
    return {
        "job_title": job_title,
        "required_skills": req_skills,
        "matching_skills": matching,
        "missing_skills": missing,
        "experience_requirement_detected": "Entry / Internship / Junior" if exp_match else "Check JD Years Required",
        "education_match": edu_match,
        "estimated_compatibility_score": estimated_score,
        "score_breakdown": {
            "keyword_match_percentage": round(skill_match_pct, 1),
            "tfidf_cosine_similarity": round(tfidf_sim, 1),
            "formula": "0.60 * keyword_match + 0.40 * tfidf_similarity"
        },
        "disclaimer": "Estimated compatibility score using keyword overlap and TF-IDF similarity; does not reproduce proprietary commercial ATS scoring systems."
    }


def generate_career_roadmap_and_gaps(db: Session, user_id: str, target_role: str) -> Dict[str, Any]:
    """Generate personalized career roadmap, identify skill gaps, and recommend projects."""
    tpl = _match_role_template(target_role)
    resumes = db.query(Resume).filter(Resume.user_id == user_id).all()
    user_skills_db = db.query(CareerSkill).filter(CareerSkill.user_id == user_id).all()

    student_skills = set(s.skill_name.lower() for s in user_skills_db)
    for r in resumes:
        for sk in json.loads(r.skills_json or "[]"):
            student_skills.add(sk.lower())

    required_skills = tpl["skills"]
    missing = [sk for sk in required_skills if sk.lower() not in student_skills]

    # Save Roadmap
    milestones = [
        {"phase": f"Milestone {i+1}", "title": f"Master {sk}", "status": "Completed" if sk.lower() in student_skills else "Pending"}
        for i, sk in enumerate(required_skills)
    ]
    comp_pct = round(((len(required_skills) - len(missing)) / max(1, len(required_skills))) * 100.0, 1)

    roadmap = CareerRoadmap(
        user_id=user_id,
        target_role=target_role,
        skills_json=json.dumps(required_skills),
        resources_json=json.dumps(["Learnify AI Tutor", "NPTEL Core CS", "Official Documentation"]),
        projects_json=json.dumps([p["title"] for p in tpl["projects"]]),
        certifications_json=json.dumps(tpl["certifications"]),
        milestones_json=json.dumps(milestones),
        completion_percentage=comp_pct
    )
    db.add(roadmap)

    # Refresh SkillGaps
    db.query(SkillGap).filter(SkillGap.user_id == user_id, SkillGap.target_role == target_role).delete()
    gaps_created = []
    for m_sk in missing:
        sg = SkillGap(
            user_id=user_id,
            target_role=target_role,
            missing_skill=m_sk,
            priority="High",
            current_level="None",
            required_level="Proficient",
            recommended_action=f"Practice {m_sk} via Learnify AI Tutor and build a mini-project."
        )
        db.add(sg)
        gaps_created.append(sg)

    # Refresh ProjectRecommendations
    db.query(ProjectRecommendation).filter(ProjectRecommendation.user_id == user_id, ProjectRecommendation.target_role == target_role).delete()
    projs_created = []
    for p in tpl["projects"]:
        pr = ProjectRecommendation(
            user_id=user_id,
            target_role=target_role,
            title=p["title"],
            problem_statement=p["problem_statement"],
            tech_stack_json=json.dumps(p["tech_stack"]),
            required_skills_json=json.dumps(p["required_skills"]),
            roadmap_steps_json=json.dumps(p["roadmap"]),
            expected_outcome=p["expected_outcome"],
            difficulty="Intermediate"
        )
        db.add(pr)
        projs_created.append(pr)

    db.commit()
    db.refresh(roadmap)
    return {"roadmap": roadmap, "skill_gaps": gaps_created, "projects": projs_created}


def start_mock_interview(db: Session, user_id: str, mode: str, target_role: str) -> MockInterview:
    """Start an interactive AI Mock Interview across HR, Technical, Behavioural, Coding, or Project-based."""
    interview = MockInterview(
        user_id=user_id,
        mode=mode,
        target_role=target_role,
        status="Active",
        current_index=1,
        total_questions=4
    )
    db.add(interview)
    db.flush()

    q_bank = {
        "HR": f"Tell me about yourself and why you are interested in a {target_role} position.",
        "Technical": f"Explain the core architecture, data structures, or algorithms essential for a {target_role}.",
        "Behavioural": "Describe a challenging technical bug or team conflict you faced and how you resolved it (use STAR format).",
        "Coding": "How do you approach optimizing an O(n^2) brute-force algorithm down to O(n log n) or O(n)? Give an example.",
        "Project-based": "Walk me through the most complex software or engineering project on your resume and its key trade-offs."
    }
    first_q = q_bank.get(mode, q_bank["Technical"])
    db.add(InterviewQuestion(
        interview_id=interview.id,
        question_order=1,
        question_text=first_q,
        focus_area=mode
    ))
    db.commit()
    db.refresh(interview)
    return interview


def evaluate_interview_response(db: Session, interview: MockInterview, answer_text: str) -> Dict[str, Any]:
    """Evaluate interview answer across 5 communication & technical dimensions (labeled as practice feedback)."""
    words = len((answer_text or "").strip().split())
    has_structure = any(k in answer_text.lower() for k in ["first", "because", "example", "result", "complexity", "implemented"])

    tech = round(min(100.0, max(30.0, (words / 30.0) * 85.0)), 1)
    clarity = round(min(100.0, 70.0 + (15.0 if has_structure else 0.0)), 1)
    relevance = round(min(100.0, 65.0 + (words * 0.5)), 1)
    completeness = round(min(100.0, (words / 35.0) * 90.0), 1)
    comm = round((clarity + relevance) / 2.0, 1)
    overall = round((tech + clarity + relevance + completeness + comm) / 5.0, 1)

    feedback = (
        "Practice Feedback: Strong structured response."
        if overall >= 75 else
        "Practice Feedback: Expand with concrete examples, measurable outcomes, and clear STAR structure."
    )

    last_q = interview.questions[-1] if interview.questions else None
    db.add(InterviewAnswer(
        interview_id=interview.id,
        question_id=last_q.id if last_q else None,
        answer_text=answer_text,
        technical_score=tech,
        clarity_score=clarity,
        relevance_score=relevance,
        completeness_score=completeness,
        communication_score=comm,
        overall_score=overall,
        feedback=feedback,
        is_practice_feedback=True
    ))

    scores = [a.overall_score for a in interview.answers] + [overall]
    interview.average_score = round(sum(scores) / len(scores), 1)

    if interview.current_index >= interview.total_questions:
        interview.status = "Completed"
        interview.feedback_summary = f"Completed {interview.total_questions} {interview.mode} questions. Average practice score: {interview.average_score}%."
        db.commit()
        return {
            "status": "Completed",
            "evaluation": {"overall_score": overall, "technical": tech, "clarity": clarity, "relevance": relevance, "completeness": completeness, "communication": comm, "feedback": feedback, "is_practice_feedback": True},
            "next_question": None
        }

    interview.current_index += 1
    next_q_text = f"Follow-up ({interview.current_index}/{interview.total_questions}): How would you handle edge cases, scalability, or failure recovery in that scenario?"
    db.add(InterviewQuestion(
        interview_id=interview.id,
        question_order=interview.current_index,
        question_text=next_q_text,
        focus_area=interview.mode
    ))
    db.commit()
    return {
        "status": "Active",
        "evaluation": {"overall_score": overall, "technical": tech, "clarity": clarity, "relevance": relevance, "completeness": completeness, "communication": comm, "feedback": feedback, "is_practice_feedback": True},
        "next_question": next_q_text
    }


def analyze_github_profile(db: Session, user_id: str, github_url_or_username: str) -> GitHubAnalysis:
    """Call public GitHub REST API with rate-limit & error handling."""
    username = github_url_or_username.rstrip("/").split("/")[-1].strip()
    profile_url = f"https://github.com/{username}"
    api_url = f"https://api.github.com/users/{username}/repos?sort=updated&per_page=10"

    repos_summary = []
    languages: Dict[str, int] = {}
    api_status = "success"
    readme_score = 0.0
    completeness = 0.0
    recommendations = []

    try:
        resp = httpx.get(api_url, headers={"User-Agent": "Learnify-AI-2.0"}, timeout=6.0)
        if resp.status_code == 200:
            repos = resp.json()
            for r in repos:
                lang = r.get("language") or "Other"
                languages[lang] = languages.get(lang, 0) + 1
                desc = r.get("description") or ""
                repos_summary.append({
                    "name": r.get("name"),
                    "description": desc,
                    "language": lang,
                    "stars": r.get("stargazers_count", 0)
                })
            with_desc = sum(1 for r in repos_summary if r["description"])
            readme_score = round((with_desc / max(1, len(repos_summary))) * 100.0, 1)
            completeness = round(min(100.0, (len(repos_summary) * 10.0) * 0.5 + readme_score * 0.5), 1)
            if readme_score < 70:
                recommendations.append("Add concise descriptions and README documentation to all public repositories.")
            if len(repos_summary) < 5:
                recommendations.append("Build and pin at least 3-5 end-to-end projects showcasing your target stack.")
        elif resp.status_code in (403, 429):
            api_status = "rate_limited"
            recommendations.append("GitHub public API rate limit reached; try again later or add a token.")
        else:
            api_status = f"http_{resp.status_code}"
            recommendations.append(f"Could not fetch public repositories for '{username}' (HTTP {resp.status_code}).")
    except Exception as e:
        api_status = "network_unavailable"
        recommendations.append(f"GitHub API unreachable ({str(e)[:60]}). Ensure outbound internet access is enabled.")

    record = GitHubAnalysis(
        user_id=user_id,
        github_username=username,
        profile_url=profile_url,
        public_repos_count=len(repos_summary),
        languages_json=json.dumps(languages),
        repos_summary_json=json.dumps(repos_summary),
        readme_quality_score=readme_score,
        portfolio_completeness_score=completeness,
        recommendations_json=json.dumps(recommendations or ["Strong public repository portfolio."]),
        api_status=api_status
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def compute_placement_readiness(db: Session, user_id: str) -> PlacementReadiness:
    """Compute transparent, configurable placement readiness estimate (never a guarantee of employment)."""
    resume = db.query(Resume).filter(Resume.user_id == user_id).order_by(Resume.updated_at.desc()).first()
    roadmap = db.query(CareerRoadmap).filter(CareerRoadmap.user_id == user_id).order_by(CareerRoadmap.created_at.desc()).first()
    interviews = db.query(MockInterview).filter(MockInterview.user_id == user_id).all()
    coding_passed = db.query(CodingSubmission).filter(CodingSubmission.user_id == user_id, CodingSubmission.status == "Passed").count()
    gh = db.query(GitHubAnalysis).filter(GitHubAnalysis.user_id == user_id).order_by(GitHubAnalysis.created_at.desc()).first()

    resume_score = resume.completion_score if resume else 0.0
    roadmap_score = roadmap.completion_percentage if roadmap else 0.0
    skill_score = roadmap_score
    coding_score = round(min(100.0, coding_passed * 25.0), 1)
    interview_score = round(sum(i.average_score for i in interviews) / len(interviews), 1) if interviews else 0.0
    portfolio_score = gh.portfolio_completeness_score if gh else 0.0

    overall = round(
        0.20 * resume_score +
        0.20 * skill_score +
        0.20 * coding_score +
        0.20 * interview_score +
        0.10 * portfolio_score +
        0.10 * roadmap_score,
        1
    )

    criteria = "Weights: 20% Resume Completion + 20% Skill Coverage + 20% Coding Practice + 20% Mock Interviews + 10% GitHub Portfolio + 10% Roadmap Progress."
    pr = PlacementReadiness(
        user_id=user_id,
        overall_score=overall,
        resume_score=resume_score,
        skill_score=skill_score,
        coding_score=coding_score,
        interview_score=interview_score,
        portfolio_score=portfolio_score,
        roadmap_score=roadmap_score,
        criteria_explanation=criteria
    )
    db.add(pr)
    db.commit()
    db.refresh(pr)
    return pr
