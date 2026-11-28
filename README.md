# Learnify AI 2.0

**Learnify AI 2.0** is a scalable, full-stack, multi-provider AI learning platform supporting students across all education levels (Primary School, Middle School, High School, Competitive Exams, Undergraduate, Postgraduate, and Self-Learners).

---

## Technology Stack

- **Frontend (`client/`)**: Next.js 16 (App Router, Turbopack), React 19, TypeScript 5, Tailwind CSS 4, Framer Motion, Zustand, Axios, Recharts, KaTeX, React Markdown
- **Backend (`backend/`)**: Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, Uvicorn
- **Database**: SQLite (zero-config local dev) or PostgreSQL + `pgvector` (production)
- **AI Providers**: OpenAI, Google Gemini, Anthropic Claude, Groq, OpenRouter, and Ollama (local)
- **Authentication & Docs**: JWT access + refresh tokens (`python-jose`), bcrypt (`passlib`), RBAC (`student` / `admin`), Swagger UI (`/docs`), ReDoc (`/redoc`)

---

## Folder Structure

```text
Learnify-ai-main/
├── backend/
│   ├── alembic/                  # Versioned database migrations
│   │   ├── versions/             # Migration scripts (head: b2d2f320a0e7)
│   │   └── env.py
│   ├── app/
│   │   ├── core/                 # Config, DB engine/session, JWT & bcrypt security
│   │   ├── models/               # SQLAlchemy 2.0 models (users, profiles, chat, docs, notes, quizzes, etc.)
│   │   ├── routers/              # Modular FastAPI routers (/api/v1/*)
│   │   ├── schemas/              # Pydantic v2 request/response schemas
│   │   ├── services/             # Business logic, RAG, and centralized AI provider registry
│   │   └── main.py               # FastAPI app, logging, error handlers, CORS, health checks
│   ├── tests/                    # Automated pytest unit & API integration tests
│   ├── .env.example              # Safe environment variable template
│   ├── alembic.ini
│   ├── Dockerfile
│   └── requirements.txt
├── client/
│   ├── src/
│   │   ├── app/                  # Next.js App Router pages (10 core features)
│   │   ├── components/           # Reusable UI components
│   │   ├── lib/api.ts            # Centralized Axios client with JWT & refresh interceptor
│   │   └── store/authStore.ts    # Zustand auth state
│   └── package.json
├── docker-compose.yml
└── README.md
```

---

## Core Features (10 Core Modules)

1. **Universal AI Tutor 24/7** (`/dashboard/chat`) — Streaming chat, conversation history, web search, memory, and voice/image support
2. **Personalized Learning** (`/dashboard/personalized-learning`) — Education-level preferences, learning goals, subject preferences, and adaptive difficulty
3. **AI Study Planner** (`/dashboard/tasks`) — Daily/weekly/monthly study plans, priorities, task completion, and XP tracking
4. **AI Notes Generator** (`/dashboard/notes`) — Topic, document, syllabus, and chat-to-notes generation with Markdown/LaTeX export
5. **AI PDF Assistant** (`/dashboard/documents`) — PDF/DOCX/PPTX/TXT upload, page-preserving chunking, search, summaries, and citation-grounded RAG Q&A
6. **AI Question Generator** (`/dashboard/questions`) — 12 question types, adaptive difficulty, timed quizzes, automatic + AI-assisted evaluation, and question improvements
7. **AI Problem Solver** (`/dashboard/problem-solver`) — Step-by-step Math/Physics/Chemistry/Biology/Programming solutions, LaTeX rendering, AST/chemical verification, OCR upload, and follow-ups
8. **Voice & Image Learning** (`/dashboard/voice-image`) — Speech-to-text (Web Speech API + Whisper fallback), adjustable TTS, image upload, and multimodal conversations
9. **Smart Progress Tracker** (`/dashboard/learning-brain`) — Real DB-backed topic mastery, study hours, quiz trends, consistency streaks, and AI insights
10. **AI Learning Recommendations** (`/recommendations`) — Personalized next steps, weak areas, revision, practice, verified resources, and goals with Save/Dismiss/Complete/Feedback
10. **Career & Placement Readiness** (`/career/*`, `/resume-analyzer`, `/mock-interview`)

---

## Installation & Setup

### 1. Environment Configuration
Copy `backend/.env.example` to `backend/.env` and configure at least one AI provider (or run local Ollama):
```bash
cp backend/.env.example backend/.env
```
Set `DATABASE_URL` to SQLite for local dev or PostgreSQL for production:
```env
DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/learnify_ai
```

### 2. Backend Setup & Database Migrations
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Frontend Setup
```bash
cd client
npm install
npm run dev
```
Open `http://localhost:3000`.

---

## API Documentation & Health Checks

- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`
- **OpenAPI JSON**: `http://localhost:8000/openapi.json`
- **Health Check**: `GET /health` or `GET /api/v1/health`
- **Readiness Check**: `GET /ready` or `GET /api/v1/ready`
- **AI Provider Connectivity**: `GET /api/v1/ai/health`

---

## Database Architecture & Entity Relationships

Learnify AI uses **SQLAlchemy 2.0** + **Alembic** supporting **PostgreSQL + `pgvector`** (production) and **SQLite** (zero-config local dev):

- `users` (1) → (1) `student_profiles`, `user_preferences`, `ai_user_preferences`, `learning_metrics`
- `users` (1) → (N) `ai_conversations` (1) → (N) `ai_messages` (1) → (N) `ai_message_attachments`
- `users` (1) → (N) `documents` (1) → (N) `document_chunks`
- `users` (1) → (N) `study_goals` (1) → (N) `study_schedule_items`, `study_tasks`
- `users` (1) → (N) `generated_notes`, `generated_questions`, `quiz_sessions`, `topic_performance`, `recommendations`
- `ai_provider_settings`: non-secret AI provider configuration metadata (never stores API keys)

### Local PostgreSQL + pgvector Setup
```sql
CREATE DATABASE learnify_ai;
\c learnify_ai
CREATE EXTENSION IF NOT EXISTS vector;
```
Set `DATABASE_URL=postgresql+psycopg2://postgres:YOUR_PASSWORD@localhost:5432/learnify_ai` in `backend/.env`.

### Database Migrations & Initialization
```bash
cd backend
alembic upgrade head          # Apply all migrations (including pgvector & ai_provider_settings)
alembic current               # Verify current revision (head: c3f9a1b2e4d5)
alembic downgrade -1          # Rollback the latest migration safely
python scripts/init_db.py     # Ensure pgvector extension + seed non-secret AI provider metadata
```

---

## Organized REST API (`/api/v1/*`)

- `/api/v1/auth` — Register, login, refresh, logout, demo, profile me, password reset
- `/api/v1/users` — Admin paginated user directory (`RBAC`), `/me`
- `/api/v1/profile` — Student profile read/update
- `/api/v1/chat` — Paginated conversations & messages
- `/api/v1/documents` — Document upload, extraction, Q&A
- `/api/v1/notes` — AI notes generation & management
- `/api/v1/planner` — Paginated study goals & schedules
- `/api/v1/quizzes` — Quiz generation & paginated attempts
- `/api/v1/progress` — Learning progress metrics & topic mastery
- `/api/v1/recommendations` — Paginated adaptive recommendations
- `/api/v1/ai` — Universal AI tutor, streaming, provider health (`/ai/health`), non-secret provider metadata (`/ai/providers/settings`)

---

## Testing

```bash
# Backend unit & API integration tests
cd backend
pytest -v tests/test_foundation_and_auth.py tests/test_voice_and_image_tutor.py

# Frontend TypeScript & production build check
cd client
npx tsc --noEmit
npm run build
```

---

## Deployment

### 1. Backend (Render / Docker + PostgreSQL)
- Use `render.yaml` (Blueprint) or `backend/Dockerfile`.
- Configure environment variables:
  - `ENVIRONMENT=production`
  - `SECRET_KEY=<long-random-secret>`
  - `DATABASE_URL=postgresql+psycopg2://...`
  - `BACKEND_CORS_ORIGINS=["https://app.yourdomain.com"]`
  - At least one cloud AI provider key (`OPENAI_API_KEY`, `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, `GROQ_API_KEY`, or `OPENROUTER_API_KEY`)
- Startup command runs `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 2`.
- Health & Readiness endpoints for uptime monitors: `/api/v1/health` and `/api/v1/ready`.

### 2. Frontend (Vercel)
- Deploy from repo root using `vercel.json` (`cd client && npm install && npm run build`).
- Set `NEXT_PUBLIC_API_URL=https://api.yourdomain.com/api/v1` in Vercel Project Environment Variables.

### 3. Custom Domain & HTTPS
- Point `app.yourdomain.com` (`CNAME` -> `cname.vercel-dns.com`) for the frontend and `api.yourdomain.com` (`CNAME` -> your Render/cloud host) for the backend.
- Both Vercel and Render automatically provision and renew TLS/SSL certificates (`https://`).

### 4. Future Updates
1. Pull/merge changes and run `backend` tests (`pytest`) and `client` checks (`npx tsc --noEmit && npm run build`).
2. Create any new schema migrations with `alembic revision --autogenerate -m "..."` (never delete production data).
3. Push to your main branch; Render runs `alembic upgrade head` automatically before starting `uvicorn`, and Vercel rebuilds `client/`.

---

## Backup & Disaster Recovery

- **Schedule**:
  - Daily backup: `0 2 * * *` (02:00 UTC) -> `python backend/scripts/backup.py --tier daily`
  - Weekly backup: `0 3 * * 0` (Sunday 03:00 UTC) -> `python backend/scripts/backup.py --tier weekly`
- **Storage Location**: `backend/backups/backup_<timestamp>_<tier>/` (excluded from Git via `.gitignore`; mount a persistent volume in Docker/Render).
- **Retention Policy**: Keeps the **7 most recent daily** backups and **4 most recent weekly** backups automatically.
- **Encryption**: Set `BACKUP_ENCRYPTION_KEY` (Fernet key) in `backend/.env` to encrypt both database dumps and `uploads.tar.gz` at rest. SHA-256 checksums are recorded in `manifest.json`.
- **Recovery Procedures** (test in a staging target before overwriting production):
  1. **Database & Uploads Restoration**:
     ```bash
     cd backend
     python scripts/restore.py --bundle-dir backups/backup_<ts>_daily --target-db-url "$TARGET_DATABASE_URL" --target-uploads-parent ./restored_files
     ```
     (For local SQLite, pass `--target-db ./restored.db`.)
  2. **Alembic Migration Recovery**: Run `alembic current` and `alembic upgrade head` (or `alembic downgrade -1` if rolling back a faulty migration).
  3. **Accidental Data Deletion**: Restore the latest verified bundle into a staging database, extract the affected user rows, and re-insert without overwriting newer live records.

---

## Documentation Index

| Document | Description |
|---|---|
| [Render Deployment Readiness Guide (MD)](docs/RENDER_DEPLOYMENT_READINESS.md) | **Step-by-step Render Web Service & PostgreSQL deployment blueprint & audit** |
| [Final Production Deployment Report (MD)](docs/LEARNIFY_AI_2.0_FINAL_DEPLOYMENT_REPORT.md) | Official Production Deployment, Cloud Architecture & Launch Verdict Report |
| [Complete Project Development Report (MD)](docs/LEARNIFY_AI_2.0_COMPLETE_PROJECT_REPORT.md) | Official 18-Stage & 10-Core-Feature Master Audit Report |
| [Complete Project Report (PDF)](docs/LEARNIFY_AI_2.0_COMPLETE_PROJECT_REPORT.pdf) | Executive 4-Page Formatted PDF for Academic / Internship Review |
| [18-Stage Development Tracker](docs/LEARNIFY_AI_2.0_STAGE_TRACKER.md) | Detailed verification, evidence, and remaining roadmap for all 18 stages |
| [Technical Architecture](docs/TECHNICAL_ARCHITECTURE.md) | Full technical architecture — frontend, backend, DB, auth, AI, deployment |
| [System Architecture & Diagrams](docs/ARCHITECTURE.md) | High-level architecture overview with Mermaid diagrams |
| [API Reference](docs/API_REFERENCE.md) | All `/api/v1/*` endpoints — also at `/docs` (Swagger) and `/redoc` |
| [Database Schema & ER Diagram](docs/DATABASE.md) | ER diagram, table descriptions, Alembic migration commands |
| [Developer Guide](docs/DEVELOPER_GUIDE.md) | Folder structure, adding features, debugging tips |
| [Demo Script](docs/DEMO_SCRIPT.md) | 10-step live demo flow + feature checklist |
| [Presentation Outline](docs/PRESENTATION_OUTLINE.md) | 14-slide presentation structure |
| [Technical Interview Q&A](docs/TECHNICAL_INTERVIEW_QA.md) | Q&A on React, FastAPI, JWT, LLM, RAG, deployment |
| [Known Limitations](docs/KNOWN_LIMITATIONS.md) | 32 known limitations with severity and workarounds |
| [Internship & Academic Report](docs/INTERNSHIP_REPORT.md) | Full academic/internship report |
| [Final Report](docs/FINAL_REPORT.md) | Complete delivery summary — all features, tests, and deployment checklist |
| [License (MIT)](LICENSE) | MIT License |

## Screenshots

> Add screenshots of the Coral (`#FF6B5E`) Light/Dark UI here (Dashboard, AI Tutor 24/7, PDF Assistant, Question Generator, Problem Solver, Smart Progress Tracker, and AI Recommendations).
