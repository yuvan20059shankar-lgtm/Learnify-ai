"""
Learnify AI 2.0 - Phase 6: ML Academic Performance Prediction & Student Success Intelligence Service
Implements Linear Regression, Random Forest, Gradient Boosting, Decision Tree Classifier, K-Means Clustering,
Chronological Splitting, Cross-Validation, Joblib Persistence, and Configurable University Grading Rules.
"""
import os
import json
import math
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional, Tuple
import joblib
import numpy as np
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.tree import DecisionTreeClassifier
from sklearn.cluster import KMeans
from sklearn.model_selection import KFold, cross_val_score, GridSearchCV
from sklearn.metrics import (
    mean_absolute_error,
    root_mean_squared_error,
    r2_score,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix
)
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.student_profile import StudentProfile
from app.models.academic import Subject, StudyTask, StudySession, AcademicResult
from app.models.learning_brain import LearningProfile, WeaknessRecord, Recommendation
from app.models.academic_intelligence import (
    GradingRuleConfig,
    AcademicRecord,
    SemesterResult,
    SubjectResult,
    PredictionHistory,
    AcademicRisk,
    MLModelMetadata,
    SimulationHistory
)

ML_ARTIFACTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "ml_artifacts")
os.makedirs(ML_ARTIFACTS_DIR, exist_ok=True)

MIN_SAMPLES_FOR_ML = 6

FEATURE_NAMES = [
    "previous_semester_gpa",
    "internal_marks",
    "midterm_marks",
    "assignment_marks",
    "quiz_marks",
    "credits",
    "study_hours_7d",
    "consistency_score"
]


def get_or_create_grading_config(db: Session, user_id: str) -> GradingRuleConfig:
    cfg = db.query(GradingRuleConfig).filter(GradingRuleConfig.user_id == user_id).first()
    if not cfg:
        try:
            cfg = GradingRuleConfig(user_id=user_id)
            db.add(cfg)
            db.commit()
            db.refresh(cfg)
        except IntegrityError:
            db.rollback()
            cfg = db.query(GradingRuleConfig).filter(GradingRuleConfig.user_id == user_id).first()
    return cfg


def calculate_weighted_percentage(
    internal: Optional[float],
    midterm: Optional[float],
    endterm: Optional[float],
    assignment: Optional[float],
    quiz: Optional[float],
    cfg: GradingRuleConfig
) -> float:
    """Compute weighted percentage over all provided assessment components."""
    components = [
        (internal, cfg.internal_weight),
        (midterm, cfg.midterm_weight),
        (endterm, cfg.endterm_weight),
        (assignment, cfg.assignment_weight),
        (quiz, cfg.quiz_weight)
    ]
    present = [(val, w) for val, w in components if val is not None]
    if not present:
        return 0.0
    total_w = sum(w for _, w in present)
    if total_w <= 0:
        return round(sum(v for v, _ in present) / len(present), 2)
    weighted = sum(v * w for v, w in present) / total_w
    return round(max(0.0, min(100.0, weighted)), 2)


def percentage_to_grade(pct: float, cfg: GradingRuleConfig) -> Tuple[str, float]:
    """Convert percentage to grade letter and grade point using configurable boundaries."""
    boundaries = json.loads(cfg.grade_boundaries_json or "[]")
    boundaries.sort(key=lambda b: b["min_pct"], reverse=True)
    for b in boundaries:
        if pct >= b["min_pct"]:
            return b["letter"], float(b["point"])
    return "F", 0.0


def classify_performance_label(pct: float) -> str:
    if pct >= 85.0:
        return "Excellent"
    elif pct >= 70.0:
        return "Good"
    elif pct >= 50.0:
        return "Average"
    return "Needs Improvement"


def recompute_semester_results(db: Session, user_id: str) -> List[SemesterResult]:
    """Recompute credit-weighted SGPA and cumulative CGPA from AcademicRecord rows."""
    cfg = get_or_create_grading_config(db, user_id)
    records = db.query(AcademicRecord).filter(AcademicRecord.user_id == user_id).order_by(AcademicRecord.semester.asc()).all()

    db.query(SemesterResult).filter(SemesterResult.user_id == user_id).delete()
    if not records:
        db.commit()
        return []

    by_sem: Dict[int, List[AcademicRecord]] = {}
    for r in records:
        by_sem.setdefault(r.semester, []).append(r)

    cum_points = 0.0
    cum_credits = 0.0
    sem_results = []

    for sem_num in sorted(by_sem.keys()):
        sem_recs = by_sem[sem_num]
        sem_credits = sum(r.credits for r in sem_recs)
        sem_points = sum(r.credits * r.grade_point for r in sem_recs)
        sgpa = round(sem_points / sem_credits, 2) if sem_credits > 0 else 0.0

        cum_credits += sem_credits
        cum_points += sem_points
        cgpa = round(cum_points / cum_credits, 2) if cum_credits > 0 else 0.0
        backlogs = sum(1 for r in sem_recs if r.backlog_status or r.grade_point == 0.0)

        sr = SemesterResult(
            user_id=user_id,
            semester=sem_num,
            total_credits=sem_credits,
            sgpa=sgpa,
            cumulative_cgpa=cgpa,
            backlogs_count=backlogs,
            grading_scale_name=cfg.university_name
        )
        db.add(sr)
        db.flush()

        for r in sem_recs:
            db.add(SubjectResult(
                user_id=user_id,
                semester_result_id=sr.id,
                subject_id=r.subject_id,
                subject_name=r.subject_name,
                credits=r.credits,
                marks_percentage=r.total_percentage,
                grade_point=r.grade_point,
                trend="Stable"
            ))
        sem_results.append(sr)

    # Update StudentProfile current_cgpa if present
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
    if profile and sem_results:
        profile.current_cgpa = sem_results[-1].cumulative_cgpa

    db.commit()
    return sem_results


def _build_feature_matrix(db: Session, user_id: str, records: List[AcademicRecord]) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Engineer features from AcademicRecord + StudySession + LearningProfile sorted chronologically."""
    sessions = db.query(StudySession).filter(StudySession.user_id == user_id).all()
    lp = db.query(LearningProfile).filter(LearningProfile.user_id == user_id).first()

    study_hours = round(sum(s.duration_minutes for s in sessions) / 60.0, 2)
    consistency = lp.consistency_score if lp else 50.0

    X_rows = []
    y_reg = []
    y_cls = []

    for r in records:
        prev_gpa = r.previous_semester_gpa if r.previous_semester_gpa is not None else (r.previous_cgpa if r.previous_cgpa is not None else np.nan)
        X_rows.append([
            prev_gpa,
            r.internal_marks if r.internal_marks is not None else np.nan,
            r.midterm_marks if r.midterm_marks is not None else np.nan,
            r.assignment_marks if r.assignment_marks is not None else np.nan,
            r.quiz_marks if r.quiz_marks is not None else np.nan,
            r.credits,
            study_hours,
            consistency
        ])
        y_reg.append(r.total_percentage)
        y_cls.append(classify_performance_label(r.total_percentage))

    return np.array(X_rows, dtype=float), np.array(y_reg, dtype=float), np.array(y_cls)


def train_and_evaluate_models(db: Session, user_id: str) -> Dict[str, Any]:
    """
    Train & evaluate Linear Regression, Random Forest, Gradient Boosting, Decision Tree Classifier, and K-Means.
    Uses chronological splitting to prevent future-semester data leakage.
    Refuses to fabricate ML accuracy when < MIN_SAMPLES_FOR_ML real records exist.
    """
    records = (
        db.query(AcademicRecord)
        .filter(AcademicRecord.user_id == user_id)
        .order_by(AcademicRecord.semester.asc(), AcademicRecord.created_at.asc())
        .all()
    )

    n = len(records)
    if n < MIN_SAMPLES_FOR_ML:
        return {
            "status": "insufficient_real_data",
            "samples_available": n,
            "samples_required": MIN_SAMPLES_FOR_ML,
            "message": f"Only {n} academic record(s) found. At least {MIN_SAMPLES_FOR_ML} chronological records are required before training ML models to avoid overfitting.",
            "models": []
        }

    X, y_reg, y_cls = _build_feature_matrix(db, user_id, records)

    # Chronological Split (75% earlier semesters/records -> train, 25% latest -> test)
    split_idx = max(4, int(n * 0.75))
    if split_idx >= n:
        split_idx = n - 2
    X_train, X_test = X[:split_idx], X[split_idx:]
    y_reg_train, y_reg_test = y_reg[:split_idx], y_reg[split_idx:]
    y_cls_train, y_cls_test = y_cls[:split_idx], y_cls[split_idx:]

    user_ml_dir = os.path.join(ML_ARTIFACTS_DIR, user_id)
    os.makedirs(user_ml_dir, exist_ok=True)

    # Clear previous metadata for clean refresh
    db.query(MLModelMetadata).filter(MLModelMetadata.model_artifact_path.like(f"%{user_id}%")).delete(synchronize_session=False)

    models_summary = []
    preprocessing_desc = "Median imputation (SimpleImputer) + z-score standardization (StandardScaler); chronological 75/25 split."
    limitations_desc = f"Trained on {n} personal records. Small sample sizes may exhibit variance; predictions are statistical estimates, not guarantees."

    # 1. Regression Models (Linear, Random Forest, Gradient Boosting)
    rf_estimator = RandomForestRegressor(random_state=42)
    if len(X_train) >= 6:
        rf_grid = GridSearchCV(
            rf_estimator,
            param_grid={"n_estimators": [50, 100], "max_depth": [3, 5, None]},
            cv=min(3, len(X_train)),
            scoring="neg_mean_absolute_error"
        )
    else:
        rf_grid = RandomForestRegressor(n_estimators=80, max_depth=4, random_state=42)

    reg_models = {
        "Linear Regression": LinearRegression(),
        "Random Forest Regressor": rf_grid,
        "Gradient Boosting Regressor": GradientBoostingRegressor(n_estimators=60, learning_rate=0.05, max_depth=3, random_state=42)
    }

    for name, est in reg_models.items():
        pipe = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("model", est)
        ])
        pipe.fit(X_train, y_reg_train)
        preds = pipe.predict(X_test)

        mae = round(float(mean_absolute_error(y_reg_test, preds)), 3)
        rmse = round(float(root_mean_squared_error(y_reg_test, preds)), 3)
        r2 = round(float(r2_score(y_reg_test, preds)), 3) if len(y_reg_test) >= 2 else 0.0

        # Cross-validation if enough training samples
        cv_mae = None
        if len(X_train) >= 5:
            kf = KFold(n_splits=min(3, len(X_train)), shuffle=False)
            cv_scores = cross_val_score(pipe, X_train, y_reg_train, cv=kf, scoring="neg_mean_absolute_error")
            cv_mae = round(float(-np.mean(cv_scores)), 3)

        artifact_path = os.path.join(user_ml_dir, f"{name.lower().replace(' ', '_')}.joblib")
        joblib.dump(pipe, artifact_path)

        metrics = {"mae": mae, "rmse": rmse, "r2": r2, "cv_mae": cv_mae}
        meta = MLModelMetadata(
            model_name=name,
            model_type="regression",
            training_samples=len(X_train),
            features_used_json=json.dumps(FEATURE_NAMES),
            preprocessing_notes=preprocessing_desc,
            metrics_json=json.dumps(metrics),
            model_artifact_path=artifact_path,
            limitations=limitations_desc
        )
        db.add(meta)
        models_summary.append({"model_name": name, "type": "regression", "metrics": metrics})

    # 2. Decision Tree Classifier
    dt_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("model", DecisionTreeClassifier(max_depth=4, random_state=42))
    ])
    dt_pipe.fit(X_train, y_cls_train)
    cls_preds = dt_pipe.predict(X_test)
    labels = ["Excellent", "Good", "Average", "Needs Improvement"]

    cls_metrics = {
        "accuracy": round(float(accuracy_score(y_cls_test, cls_preds)), 3),
        "precision": round(float(precision_score(y_cls_test, cls_preds, average="weighted", zero_division=0)), 3),
        "recall": round(float(recall_score(y_cls_test, cls_preds, average="weighted", zero_division=0)), 3),
        "f1_score": round(float(f1_score(y_cls_test, cls_preds, average="weighted", zero_division=0)), 3),
        "confusion_matrix": confusion_matrix(y_cls_test, cls_preds, labels=labels).tolist(),
        "labels": labels
    }
    dt_path = os.path.join(user_ml_dir, "decision_tree_classifier.joblib")
    joblib.dump(dt_pipe, dt_path)
    db.add(MLModelMetadata(
        model_name="Decision Tree Classifier",
        model_type="classification",
        training_samples=len(X_train),
        features_used_json=json.dumps(FEATURE_NAMES),
        preprocessing_notes=preprocessing_desc,
        metrics_json=json.dumps(cls_metrics),
        model_artifact_path=dt_path,
        limitations=limitations_desc
    ))
    models_summary.append({"model_name": "Decision Tree Classifier", "type": "classification", "metrics": cls_metrics})

    # 3. K-Means Clustering
    n_clusters = min(3, n)
    km_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("model", KMeans(n_clusters=n_clusters, n_init=10, random_state=42))
    ])
    km_pipe.fit(X)
    km_metrics = {"n_clusters": n_clusters, "inertia": round(float(km_pipe.named_steps["model"].inertia_), 3)}
    km_path = os.path.join(user_ml_dir, "kmeans_clustering.joblib")
    joblib.dump(km_pipe, km_path)
    db.add(MLModelMetadata(
        model_name="K-Means Clustering",
        model_type="clustering",
        training_samples=n,
        features_used_json=json.dumps(FEATURE_NAMES),
        preprocessing_notes=preprocessing_desc,
        metrics_json=json.dumps(km_metrics),
        model_artifact_path=km_path,
        limitations=limitations_desc
    ))
    models_summary.append({"model_name": "K-Means Clustering", "type": "clustering", "metrics": km_metrics})

    db.commit()
    return {
        "status": "trained",
        "samples_available": n,
        "train_samples": len(X_train),
        "test_samples": len(X_test),
        "models": models_summary
    }


def predict_cgpa_and_semester(
    db: Session,
    user_id: str,
    hypothetical_courses: Optional[List[Dict[str, Any]]] = None,
    target_cgpa: float = 9.0
) -> Dict[str, Any]:
    """Calculate exact credit-weighted mathematical CGPA/SGPA projections alongside ML predictions if trained."""
    cfg = get_or_create_grading_config(db, user_id)
    sem_results = recompute_semester_results(db, user_id)
    records = db.query(AcademicRecord).filter(AcademicRecord.user_id == user_id).all()

    prev_credits = sum(s.total_credits for s in sem_results)
    prev_points = sum(s.total_credits * s.sgpa for s in sem_results)
    current_cgpa = sem_results[-1].cumulative_cgpa if sem_results else 0.0

    # Mathematical projection from hypothetical courses
    if hypothetical_courses:
        hyp_credits = sum(float(c.get("credits", 4.0)) for c in hypothetical_courses)
        hyp_points = sum(float(c.get("credits", 4.0)) * float(c.get("grade_point", 8.0)) for c in hypothetical_courses)
        proj_sgpa = round(hyp_points / hyp_credits, 2) if hyp_credits > 0 else current_cgpa
        proj_cgpa = round((prev_points + hyp_points) / (prev_credits + hyp_credits), 2) if (prev_credits + hyp_credits) > 0 else proj_sgpa
    else:
        proj_sgpa = sem_results[-1].sgpa if sem_results else 0.0
        proj_cgpa = current_cgpa

    # Attempt ML prediction if Random Forest artifact exists
    rf_path = os.path.join(ML_ARTIFACTS_DIR, user_id, "random_forest_regressor.joblib")
    ml_pred_cgpa = None
    ml_note = "Insufficient real academic records (< 6) to run trained ML regression; showing exact mathematical projection."

    if os.path.exists(rf_path) and records:
        try:
            pipe = joblib.load(rf_path)
            X, _, _ = _build_feature_matrix(db, user_id, records[-1:])
            pred_pct = float(pipe.predict(X)[0])
            _, pred_gp = percentage_to_grade(pred_pct, cfg)
            ml_pred_cgpa = round((prev_points + 4.0 * pred_gp) / (prev_credits + 4.0), 2) if prev_credits > 0 else pred_gp
            ml_note = "ML prediction generated from persisted Random Forest Regressor trained on your chronological records."
        except Exception:
            pass

    # Persist PredictionHistory
    hist = PredictionHistory(
        user_id=user_id,
        prediction_type="cgpa",
        target_name="Cumulative CGPA",
        mathematical_projection=proj_cgpa,
        ml_prediction=ml_pred_cgpa,
        classification_label=classify_performance_label((proj_cgpa / cfg.scale_max) * 100.0 if cfg.scale_max > 0 else 0.0),
        model_used="Credit-Weighted Formula + Random Forest" if ml_pred_cgpa else "Credit-Weighted Formula Only",
        is_insufficient_data=(ml_pred_cgpa is None),
        limitations_note=ml_note
    )
    db.add(hist)
    db.commit()

    return {
        "current_cgpa": current_cgpa,
        "projected_semester_gpa": proj_sgpa,
        "mathematical_projected_cgpa": proj_cgpa,
        "ml_predicted_cgpa": ml_pred_cgpa,
        "target_cgpa": target_cgpa,
        "difference_from_target": round(proj_cgpa - target_cgpa, 2),
        "grading_scale": cfg.university_name,
        "scale_max": cfg.scale_max,
        "semester_history": [
            {"semester": s.semester, "sgpa": s.sgpa, "cgpa": s.cumulative_cgpa, "credits": s.total_credits}
            for s in sem_results
        ],
        "is_insufficient_ml_data": ml_pred_cgpa is None,
        "explanation": ml_note
    }


def analyze_academic_risks(db: Session, user_id: str) -> List[AcademicRisk]:
    """Identify academic risks using actual records, overdue tasks, declining scores, and Phase 5 weaknesses."""
    db.query(AcademicRisk).filter(AcademicRisk.user_id == user_id).delete()

    records = db.query(AcademicRecord).filter(AcademicRecord.user_id == user_id).order_by(AcademicRecord.semester.asc()).all()
    tasks = db.query(StudyTask).filter(StudyTask.user_id == user_id).all()
    weaknesses = db.query(WeaknessRecord).filter(WeaknessRecord.user_id == user_id, WeaknessRecord.is_resolved == False).all()
    lp = db.query(LearningProfile).filter(LearningProfile.user_id == user_id).first()

    risks: List[AcademicRisk] = []

    # 1. Low quiz / total marks in AcademicRecord
    for r in records:
        if r.total_percentage < 50.0 or r.backlog_status:
            risks.append(AcademicRisk(
                user_id=user_id,
                subject_id=r.subject_id,
                risk_level="Critical" if r.backlog_status or r.total_percentage < 40 else "High",
                risk_score=round(max(20.0, 100.0 - r.total_percentage), 1),
                category="Low Subject Performance",
                warning_message=f"{r.subject_name} (Sem {r.semester}) recorded {r.total_percentage}%.",
                supporting_data_json=json.dumps({"subject": r.subject_name, "semester": r.semester, "total_percentage": r.total_percentage, "backlog": r.backlog_status})
            ))
        elif r.quiz_marks is not None and r.quiz_marks < 50.0:
            risks.append(AcademicRisk(
                user_id=user_id,
                subject_id=r.subject_id,
                risk_level="Moderate",
                risk_score=60.0,
                category="Low Quiz Performance",
                warning_message=f"Quiz score in {r.subject_name} is {r.quiz_marks}%, indicating conceptual friction.",
                supporting_data_json=json.dumps({"subject": r.subject_name, "quiz_marks": r.quiz_marks})
            ))

    # 2. Overdue tasks
    overdue = [t for t in tasks if t.status == "Overdue"]
    if overdue:
        risks.append(AcademicRisk(
            user_id=user_id,
            risk_level="High" if len(overdue) >= 2 else "Moderate",
            risk_score=min(90.0, 40.0 + len(overdue) * 15.0),
            category="Uncompleted Learning Tasks",
            warning_message=f"{len(overdue)} overdue study task(s) detected.",
            supporting_data_json=json.dumps({"overdue_count": len(overdue), "titles": [t.title for t in overdue[:3]]})
        ))

    # 3. Low consistency from Phase 5 LearningProfile
    if lp and lp.consistency_score < 35.0:
        risks.append(AcademicRisk(
            user_id=user_id,
            risk_level="Moderate",
            risk_score=round(100.0 - lp.consistency_score, 1),
            category="Inconsistent Learning Activity",
            warning_message=f"7-day learning consistency is {lp.consistency_score}%, which may affect retention.",
            supporting_data_json=json.dumps({"consistency_score": lp.consistency_score})
        ))

    # 4. Phase 5 Weaknesses bridge
    for w in weaknesses[:2]:
        if not any(w.topic_name in r.warning_message for r in risks):
            risks.append(AcademicRisk(
                user_id=user_id,
                subject_id=w.subject_id,
                risk_level=w.weakness_level,
                risk_score=round(max(30.0, 100.0 - w.accuracy_rate), 1),
                category="Phase 5 Weakness Alert",
                warning_message=f"Learning Brain flagged '{w.topic_name}': {w.reason}",
                supporting_data_json=json.dumps({"topic": w.topic_name, "accuracy_rate": w.accuracy_rate})
            ))

    for r in risks:
        db.add(r)
    db.commit()
    for r in risks:
        db.refresh(r)
    return risks


def predict_subject_performance(db: Session, user_id: str, subject_name: str) -> Dict[str, Any]:
    """Subject-wise performance trend, estimated next score, and uncertainty range."""
    records = (
        db.query(AcademicRecord)
        .filter(AcademicRecord.user_id == user_id, AcademicRecord.subject_name.ilike(f"%{subject_name}%"))
        .order_by(AcademicRecord.semester.asc(), AcademicRecord.created_at.asc())
        .all()
    )
    results = (
        db.query(AcademicResult)
        .filter(AcademicResult.user_id == user_id, AcademicResult.subject_name.ilike(f"%{subject_name}%"))
        .all()
    )

    scores = [r.total_percentage for r in records] + [(res.marks_obtained / res.max_marks) * 100.0 for res in results if res.max_marks > 0]

    if not scores:
        return {
            "subject_name": subject_name,
            "historical_scores": [],
            "trend": "Insufficient Data",
            "estimated_next_score": None,
            "uncertainty_range": None,
            "classification": "Insufficient Data",
            "recommendation": f"Add at least one academic record or assessment for '{subject_name}' to compute subject trends."
        }

    avg = sum(scores) / len(scores)
    std = float(np.std(scores)) if len(scores) >= 2 else 5.0
    trend = "Stable"
    if len(scores) >= 2:
        delta = scores[-1] - scores[0]
        trend = "Improving" if delta > 4.0 else ("Declining" if delta < -4.0 else "Stable")

    # Simple linear trend adjustment if >= 2 points
    est = round(max(0.0, min(100.0, scores[-1] + (0.3 * (scores[-1] - scores[0]) if len(scores) >= 2 else 0.0))), 1)
    low = round(max(0.0, est - std), 1)
    high = round(min(100.0, est + std), 1)

    return {
        "subject_name": subject_name,
        "historical_scores": [round(s, 1) for s in scores],
        "average_score": round(avg, 1),
        "trend": trend,
        "estimated_next_score": est,
        "uncertainty_range": [low, high],
        "classification": classify_performance_label(est),
        "recommendation": f"Focus on targeted practice tests in {subject_name}." if est < 70 else f"Maintain momentum in {subject_name} with spaced revision."
    }
