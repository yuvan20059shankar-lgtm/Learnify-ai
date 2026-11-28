# Learnify AI 2.0 — Database Documentation

## 1. Overview
Learnify AI 2.0 uses **SQLAlchemy 2.0** with **Alembic** migrations (`backend/alembic/`, current head: `d4e8f2a1c9b0`).
- **Local Development**: SQLite (`sqlite:///./learnify2.db`)
- **Production**: PostgreSQL 15+ (`postgresql+psycopg2://...`) with `pgvector` support.

## 2. Entity-Relationship Diagram

```mermaid
erDiagram
    users ||--o| student_profiles : has
    users ||--o{ subjects : enrolls
    users ||--o{ study_tasks : plans
    users ||--o{ study_sessions : logs
    users ||--o{ ai_conversations : owns
    ai_conversations ||--o{ ai_messages : contains
    users ||--o{ documents : uploads
    documents ||--o{ document_chunks : splits_into
    users ||--o{ generated_notes : creates
    users ||--o{ generated_questions : generates
    users ||--o{ quiz_sessions : attempts
    users ||--o{ solved_problems : solves
    users ||--o{ topic_performances : tracks
    users ||--o{ recommendations : receives
    recommendations ||--o{ recommendation_feedbacks : rated_by
    users ||--o{ platform_feedbacks : submits
```

## 3. Core Tables & Constraints
- **`users`**: `id` (PK, UUID), `email` (unique, indexed), `hashed_password` (bcrypt), `role` (`student` | `admin`).
- **`student_profiles`**: `user_id` (FK -> `users.id`, unique, `CASCADE`), `education_category`, `learning_goals`, `preferred_study_hours`, `learning_streak`, `xp_points`.
- **`subjects`**, **`study_tasks`**, **`study_sessions`**: Academic subjects, planner tasks (`status`: Pending/Completed), and logged study durations.
- **`ai_conversations`**, **`ai_messages`**, **`ai_message_attachments`**, **`ai_usage_logs`**: Persistent chat threads, attachments, and token/cost usage logs.
- **`documents`**, **`document_chunks`**: Uploaded PDF/DOCX/PPTX/TXT metadata (`status`: processing/indexed/failed) and page-numbered chunks + embeddings.
- **`generated_notes`**, **`generated_questions`**, **`quiz_sessions`**: Saved study notes, question bank, and timed quiz sessions (`questions_json`, `answers_json`, `results_json`, `score`, `accuracy_percent`).
- **`solved_problems`**: Problem solver history (`subject`, `topic`, `input_type`, `problem_text`, `solution_markdown`, `verification_json`, `follow_ups_json`, `is_saved`).
- **`topic_performances`**, **`learning_metrics`**: Mastery tracking (`attempts`, `correct_answers`, `accuracy_rate`, `mastery_status`).
- **`recommendations`**, **`recommendation_feedbacks`**, **`platform_feedbacks`**: Personalized recommendations (`category`, `is_saved`, `is_dismissed`, `is_completed`, `resource_url`, `is_verified_resource`) and student feedback.

## 4. Migration Commands
```bash
cd backend
alembic current               # Check current revision (d4e8f2a1c9b0)
alembic upgrade head          # Apply all pending migrations
alembic revision --autogenerate -m "describe_change"
```
