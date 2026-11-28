"""
Learnify AI 2.0 - Phase 6: Academic Performance Prediction & Student Success Intelligence Router
"""
import csv
import io
import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.routers.auth import get_current_user
from app.models.user import User
from app.models.learning_brain import WeaknessRecord, Recommendation
from app.models.academic_intelligence import (
    GradingRuleConfig,
    AcademicRecord,
    SemesterResult,
    PredictionHistory,
    AcademicRisk,
    MLModelMetadata,
    SimulationHistory
)
from app.schemas.academic_intelligence import (
    AcademicRecordCreate,
    AcademicRecordUpdate,
    AcademicRecordOut,
    PredictCGPARequest,
    PredictSubjectRequest,
    SimulatorRequest,
    GradingRuleUpdate
)
from app.services.academic_intelligence_service import (
    get_or_create_grading_config,
    calculate_weighted_percentage,
    percentage_to_grade,
    classify_performance_label,
    recompute_semester_results,
    train_and_evaluate_models,
    predict_cgpa_and_semester,
    analyze_academic_risks,
    predict_subject_performance
)

router = APIRouter(prefix="/academic", tags=["AI Academic Performance Intelligence"])


@router.get("/results", response_model=List[AcademicRecordOut])
def get_academic_results(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all academic performance records for the authenticated student."""
    return (
        db.query(AcademicRecord)
        .filter(AcademicRecord.user_id == current_user.id)
        .order_by(AcademicRecord.semester.asc(), AcademicRecord.created_at.desc())
        .all()
    )


@router.post("/results", response_model=AcademicRecordOut, status_code=status.HTTP_201_CREATED)
def create_academic_result(
    data: AcademicRecordCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Add a subject academic record, calculate weighted grade, and recompute SGPA/CGPA."""
    cfg = get_or_create_grading_config(db, current_user.id)
    total_pct = calculate_weighted_percentage(
        data.internal_marks,
        data.midterm_marks,
        data.endterm_marks,
        data.assignment_marks,
        data.quiz_marks,
        cfg
    )
    letter, point = percentage_to_grade(total_pct, cfg)

    rec = AcademicRecord(
        user_id=current_user.id,
        subject_id=data.subject_id,
        semester=data.semester,
        subject_name=data.subject_name.strip(),
        subject_code=data.subject_code,
        credits=data.credits,
        internal_marks=data.internal_marks,
        midterm_marks=data.midterm_marks,
        endterm_marks=data.endterm_marks,
        assignment_marks=data.assignment_marks,
        quiz_marks=data.quiz_marks,
        total_percentage=total_pct,
        grade_letter=letter,
        grade_point=point,
        previous_semester_gpa=data.previous_semester_gpa,
        previous_cgpa=data.previous_cgpa,
        backlog_status=data.backlog_status,
        verified_by_student=data.verified_by_student
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)

    recompute_semester_results(db, current_user.id)
    return rec


@router.put("/results/{record_id}", response_model=AcademicRecordOut)
def update_academic_result(
    record_id: str,
    data: AcademicRecordUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Edit/verify an academic record with ownership check and recompute SGPA/CGPA."""
    rec = db.query(AcademicRecord).filter(AcademicRecord.id == record_id, AcademicRecord.user_id == current_user.id).first()
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Academic record not found or access denied.")

    for field, val in data.model_dump(exclude_unset=True).items():
        if val is not None:
            setattr(rec, field, val)

    cfg = get_or_create_grading_config(db, current_user.id)
    rec.total_percentage = calculate_weighted_percentage(
        rec.internal_marks, rec.midterm_marks, rec.endterm_marks, rec.assignment_marks, rec.quiz_marks, cfg
    )
    rec.grade_letter, rec.grade_point = percentage_to_grade(rec.total_percentage, cfg)
    db.commit()
    db.refresh(rec)

    recompute_semester_results(db, current_user.id)
    return rec


@router.post("/results/import-csv")
async def import_academic_results_csv(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Bulk import academic records from CSV (columns: semester, subject_name, credits, internal_marks, midterm_marks, endterm_marks, assignment_marks, quiz_marks)."""
    content = (await file.read()).decode("utf-8", errors="ignore")
    reader = csv.DictReader(io.StringIO(content))
    cfg = get_or_create_grading_config(db, current_user.id)
    imported_count = 0

    for row in reader:
        sub_name = (row.get("subject_name") or "").strip()
        if not sub_name:
            continue
        def _opt_float(k):
            v = row.get(k)
            return float(v) if v not in (None, "", "null") else None

        internal = _opt_float("internal_marks")
        midterm = _opt_float("midterm_marks")
        endterm = _opt_float("endterm_marks")
        assign = _opt_float("assignment_marks")
        quiz = _opt_float("quiz_marks")

        pct = calculate_weighted_percentage(internal, midterm, endterm, assign, quiz, cfg)
        letter, point = percentage_to_grade(pct, cfg)

        db.add(AcademicRecord(
            user_id=current_user.id,
            semester=int(row.get("semester") or 1),
            subject_name=sub_name,
            subject_code=row.get("subject_code"),
            credits=float(row.get("credits") or 4.0),
            internal_marks=internal,
            midterm_marks=midterm,
            endterm_marks=endterm,
            assignment_marks=assign,
            quiz_marks=quiz,
            total_percentage=pct,
            grade_letter=letter,
            grade_point=point
        ))
        imported_count += 1

    db.commit()
    recompute_semester_results(db, current_user.id)
    return {"status": "imported", "imported_count": imported_count}


@router.post("/predict/cgpa")
def predict_cgpa(
    data: PredictCGPARequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Calculate credit-weighted mathematical CGPA projection and ML prediction (if sufficient real data)."""
    hyp = [c.model_dump() for c in data.hypothetical_courses] if data.hypothetical_courses else None
    return predict_cgpa_and_semester(db, current_user.id, hyp, data.target_cgpa)


@router.post("/predict/semester")
def predict_semester(
    data: PredictCGPARequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Forecast projected semester SGPA and cumulative CGPA."""
    hyp = [c.model_dump() for c in data.hypothetical_courses] if data.hypothetical_courses else None
    return predict_cgpa_and_semester(db, current_user.id, hyp, data.target_cgpa)


@router.post("/predict/subject")
def predict_subject(
    data: PredictSubjectRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Subject-wise performance trend, estimated next score, and uncertainty range."""
    return predict_subject_performance(db, current_user.id, data.subject_name)


@router.get("/performance-trends")
def get_performance_trends(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get semester GPA trends, performance classification, and historical predictions."""
    sem_results = recompute_semester_results(db, current_user.id)
    records = db.query(AcademicRecord).filter(AcademicRecord.user_id == current_user.id).all()

    avg_pct = round(sum(r.total_percentage for r in records) / len(records), 1) if records else None
    classification = classify_performance_label(avg_pct) if avg_pct is not None else "Insufficient Data"

    reasons = []
    if avg_pct is not None:
        reasons.append(f"Based on {len(records)} recorded subject result(s) with an average of {avg_pct}%.")
        backlogs = sum(1 for r in records if r.backlog_status)
        if backlogs > 0:
            reasons.append(f"{backlogs} active backlog(s) recorded.")
    else:
        reasons.append("No academic records entered yet. Add your semester marks to view classification.")

    return {
        "semester_history": [
            {"semester": s.semester, "sgpa": s.sgpa, "cgpa": s.cumulative_cgpa, "credits": s.total_credits, "backlogs": s.backlogs_count}
            for s in sem_results
        ],
        "overall_average_percentage": avg_pct,
        "performance_classification": classification,
        "classification_reasons": reasons,
        "total_records": len(records)
    }


@router.get("/risk-analysis")
def get_risk_analysis(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Run early-warning academic risk analysis using real records, tasks, and Phase 5 weaknesses."""
    risks = analyze_academic_risks(db, current_user.id)
    return {
        "risk_count": len(risks),
        "note": "Early-warning indicators highlight areas needing attention; they are not guaranteed outcomes.",
        "risks": [
            {
                "id": r.id,
                "risk_level": r.risk_level,
                "risk_score": r.risk_score,
                "category": r.category,
                "warning_message": r.warning_message,
                "supporting_data": json.loads(r.supporting_data_json or "{}"),
                "created_at": r.created_at
            }
            for r in risks
        ]
    }


@router.post("/simulator")
def run_what_if_simulator(
    data: SimulatorRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Interactive What-If Academic Simulator using configured university grading rules."""
    cfg = get_or_create_grading_config(db, current_user.id)
    sem_results = recompute_semester_results(db, current_user.id)

    prev_credits = sum(s.total_credits for s in sem_results)
    prev_points = sum(s.total_credits * s.sgpa for s in sem_results)

    sim_courses = []
    sim_credits = 0.0
    sim_points = 0.0

    for c in data.courses:
        pct = calculate_weighted_percentage(c.internal_marks, c.midterm_marks, c.endterm_marks, c.assignment_marks, c.quiz_marks, cfg)
        letter, gp = percentage_to_grade(pct, cfg)
        sim_credits += c.credits
        sim_points += c.credits * gp
        sim_courses.append({
            "subject_name": c.subject_name,
            "credits": c.credits,
            "estimated_percentage": pct,
            "estimated_grade_letter": letter,
            "estimated_grade_point": gp
        })

    proj_sgpa = round(sim_points / sim_credits, 2) if sim_credits > 0 else 0.0
    proj_cgpa = round((prev_points + sim_points) / (prev_credits + sim_credits), 2) if (prev_credits + sim_credits) > 0 else proj_sgpa
    delta = round(proj_cgpa - data.target_cgpa, 2)

    sim_record = SimulationHistory(
        user_id=current_user.id,
        scenario_name=data.scenario_name,
        inputs_json=json.dumps(sim_courses),
        projected_sgpa=proj_sgpa,
        projected_cgpa=proj_cgpa,
        target_cgpa=data.target_cgpa,
        target_delta=delta,
        grading_rule_used=cfg.university_name
    )
    db.add(sim_record)
    db.commit()

    return {
        "scenario_name": data.scenario_name,
        "courses": sim_courses,
        "estimated_semester_gpa": proj_sgpa,
        "projected_cgpa": proj_cgpa,
        "target_cgpa": data.target_cgpa,
        "difference_from_target": delta,
        "grading_rule_used": cfg.university_name
    }


@router.get("/improvement-plan")
def get_improvement_plan(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Integrate Phase 6 academic risks with Phase 5 AI Learning Brain weaknesses and recommendations."""
    risks = analyze_academic_risks(db, current_user.id)
    weaknesses = db.query(WeaknessRecord).filter(WeaknessRecord.user_id == current_user.id, WeaknessRecord.is_resolved == False).all()
    recs = db.query(Recommendation).filter(Recommendation.user_id == current_user.id, Recommendation.is_completed == False).order_by(Recommendation.ml_rank_score.desc()).limit(5).all()

    actions = []
    for r in risks[:3]:
        actions.append({
            "source": "Phase 6 Academic Risk",
            "priority": r.risk_level,
            "action": r.warning_message,
            "route": "/academic-risk"
        })
    for w in weaknesses[:3]:
        actions.append({
            "source": "Phase 5 Weakness Detector",
            "priority": w.weakness_level,
            "action": w.recommended_action,
            "route": "/weakness-analysis"
        })
    for rec in recs[:3]:
        actions.append({
            "source": "Phase 5 Hybrid Recommendation",
            "priority": rec.priority,
            "action": rec.title,
            "route": rec.action_route or "/recommendations"
        })

    return {
        "total_action_items": len(actions),
        "improvement_plan": actions
    }


@router.post("/ml/train")
def trigger_ml_training(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Train & evaluate Linear Regression, Random Forest, Gradient Boosting, Decision Tree, and K-Means on chronological student records."""
    return train_and_evaluate_models(db, current_user.id)


@router.get("/ml/metadata")
def get_ml_metadata(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve persisted ML model evaluation metrics (MAE, RMSE, R2, Accuracy, F1, Confusion Matrix) and limitations."""
    rows = db.query(MLModelMetadata).filter(MLModelMetadata.model_artifact_path.like(f"%{current_user.id}%")).all()
    return [
        {
            "id": m.id,
            "model_name": m.model_name,
            "model_type": m.model_type,
            "training_samples": m.training_samples,
            "features_used": json.loads(m.features_used_json or "[]"),
            "preprocessing_notes": m.preprocessing_notes,
            "metrics": json.loads(m.metrics_json or "{}"),
            "limitations": m.limitations,
            "trained_at": m.trained_at
        }
        for m in rows
    ]


@router.get("/grading-rules")
def get_grading_rules(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    cfg = get_or_create_grading_config(db, current_user.id)
    return {
        "university_name": cfg.university_name,
        "scale_max": cfg.scale_max,
        "internal_weight": cfg.internal_weight,
        "midterm_weight": cfg.midterm_weight,
        "endterm_weight": cfg.endterm_weight,
        "assignment_weight": cfg.assignment_weight,
        "quiz_weight": cfg.quiz_weight,
        "grade_boundaries": json.loads(cfg.grade_boundaries_json or "[]")
    }


@router.put("/grading-rules")
def update_grading_rules(
    data: GradingRuleUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    cfg = get_or_create_grading_config(db, current_user.id)
    for field, val in data.model_dump(exclude_unset=True).items():
        if val is not None:
            setattr(cfg, field, val)
    db.commit()
    db.refresh(cfg)
    recompute_semester_results(db, current_user.id)
    return {"status": "updated", "university_name": cfg.university_name, "scale_max": cfg.scale_max}
