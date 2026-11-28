# Technical Architecture — Learnify AI 2.0

> Last updated: November 2026 | Version: 2.0.0

This document is the consolidated technical architecture reference for Learnify AI 2.0. It covers frontend, backend, database, authentication, AI integration, document processing (RAG), and deployment.

---

## 1. System Overview

Learnify AI 2.0 is a full-stack, AI-powered learning platform consisting of:

- **Next.js 15 frontend** (React 19, TypeScript, Tailwind CSS)
- **FastAPI backend** (Python 3.11+, SQLAlchemy, Alembic)
- **SQLite (dev) / PostgreSQL (prod)** relational database
- **Local AI** via Ollama (`llama3.2:latest`) with optional cloud provider fallback
- **File upload** with local filesystem storage and optional cloud migration

```
┌────────────────────────────────────────────────────────────────┐
│                        Student Browser                          │
│         Next.js 15 · React 19 · TypeScript · Tailwind          │
│               Coral #FF6B5E brand · CSS Variables               │
└──────────────────────────┬─────────────────────────────────────┘
                           │ HTTPS / REST / JSON
                           │ Authorization: Bearer <JWT>
┌──────────────────────────▼─────────────────────────────────────┐
│                     FastAPI Backend                              │
│          Python 3.11 · Uvicorn · SQLAlchemy · Alembic           │
│   /api/v1/auth  /api/v1/ai  /api/v1/planner  /api/v1/notes     │
│   /api/v1/pdf   /api/v1/questions  /api/v1/progress            │
│   /api/v1/recommendations  /api/v1/feedback                     │
└──────┬──────────────┬──────────────────────────────────────────┘
       │              │
┌──────▼──────┐  ┌────▼────────────────────────────────────────┐
│  SQLite /   │  │            AI Provider Layer                  │
│ PostgreSQL  │  │  Ollama (local) · OpenAI · Gemini · Claude   │
│  Alembic    │  │  Groq · OpenRouter · Provider Registry       │
└─────────────┘  └─────────────────────────────────────────────┘
```

---

## 2. Frontend Architecture

### 2.1 Stack
| Layer | Technology |
|---|---|
| Framework | Next.js 15 (App Router) |
| UI Library | React 19 |
| Language | TypeScript 5 |
| Styling | Tailwind CSS 3 + CSS custom properties |
| State | React `useState`, `useEffect`, `useContext` |
| HTTP Client | Native `fetch` with `Authorization: Bearer` header |
| Icons | Lucide React |

### 2.2 Directory Structure
```
client/src/
├── app/                        # Next.js App Router pages
│   ├── (auth)/                 # Login / Register (unauthenticated)
│   ├── dashboard/              # Protected student dashboard
│   │   ├── layout.tsx          # Sidebar + FeedbackButton
│   │   ├── page.tsx            # Dashboard home
│   │   ├── ai-tutor/           # Feature 1
│   │   ├── personalized/       # Feature 2
│   │   ├── planner/            # Feature 3
│   │   ├── notes/              # Feature 4
│   │   ├── pdf-assistant/      # Feature 5
│   │   ├── question-generator/ # Feature 6
│   │   ├── problem-solver/     # Feature 7
│   │   ├── voice-image/        # Feature 8
│   │   ├── progress/           # Feature 9
│   │   ├── recommendations/    # Feature 10
│   │   └── admin/ai-status/    # Internal AI quality monitoring
├── components/                 # Shared components
│   ├── FeedbackModal.tsx       # Post-launch feedback widget
│   └── ...
├── lib/
│   └── api.ts                  # Typed API client helpers
└── types/                      # Shared TypeScript interfaces
```

### 2.3 CSS Design System
```css
:root {
  --accent:   #FF6B5E;   /* Coral brand colour */
  --surface:  #1e1e2e;   /* Card backgrounds   */
  --bg:       #0f0f1a;   /* Page background     */
  --text:     #e2e8f0;   /* Primary text        */
  --muted:    #64748b;   /* Secondary text      */
}
```

### 2.4 Authentication Flow (Frontend)
1. `POST /api/v1/auth/login` → receives `access_token` (JWT)
2. Token stored in `localStorage` as `learnify_token`
3. All subsequent requests include `Authorization: Bearer <token>`
4. `lib/api.ts` reads the token and injects the header automatically
5. 401 responses redirect to `/login`

---

## 3. Backend Architecture

### 3.1 Stack
| Layer | Technology |
|---|---|
| Framework | FastAPI 0.111+ |
| Server | Uvicorn (ASGI) |
| ORM | SQLAlchemy 2.0 (async-compatible) |
| Migrations | Alembic |
| Auth | python-jose (JWT RS256 / HS256) + passlib (bcrypt) |
| File upload | Python `aiofiles` + multipart |
| PDF parsing | PyMuPDF (`fitz`) |
| HTTP client | `httpx` (async) for AI provider calls |

### 3.2 Project Layout
```
backend/
├── app/
│   ├── main.py                 # FastAPI app, router registration, CORS
│   ├── core/
│   │   ├── config.py           # Settings (env vars, pydantic BaseSettings)
│   │   ├── database.py         # SQLAlchemy engine + session factory
│   │   └── security.py         # JWT encode/decode, password hashing
│   ├── models/                 # SQLAlchemy ORM models
│   ├── routers/                # FastAPI route handlers (one per feature)
│   ├── services/               # Business logic layer
│   │   ├── ai_provider_*.py    # Provider-specific AI clients
│   │   ├── provider_registry.py
│   │   ├── recommendation_ai_service.py
│   │   └── backup_service.py
│   └── schemas/                # Pydantic request/response schemas
├── alembic/                    # Migration scripts
├── scripts/                    # CLI utilities (backup.py, restore.py)
├── tests/                      # pytest test suite
└── uploads/                    # Uploaded PDFs (local dev)
```

### 3.3 Router Registration Order (`main.py`)
> [!IMPORTANT]
> `questions.quizzes_router` must be registered **after** all foundation routers to prevent the `/{quiz_id}` path from shadowing `/attempts`.

```python
app.include_router(auth_router)
app.include_router(*v1_foundation_routers)   # tutor, planner, notes, pdf, etc.
app.include_router(questions.quizzes_router) # MUST be last — avoids /attempts shadowing
app.include_router(progress_router)
app.include_router(recommendations_router)
app.include_router(feedback_router)
```

### 3.4 Middleware & Security
- **CORS**: `allow_origins` set from `CORS_ORIGINS` env var; `allow_origin_regex` disabled in production
- **Dev convenience**: `get_current_user` returns a demo user when `ENVIRONMENT=development` and no token is provided
- **Production**: Any missing or invalid token returns `401 Unauthorized`

---

## 4. Database Architecture

### 4.1 Engine
- **Development**: SQLite (`learnify2.db`) — zero-config, single file
- **Production**: PostgreSQL 15+ (set `DATABASE_URL=postgresql+asyncpg://...`)

### 4.2 Core Tables
```
users                   → students (id, email, hashed_password, education_level, …)
learning_profiles       → preferences, goals, subjects per user
study_plans             → AI-generated plan metadata
study_tasks             → individual tasks within a plan
ai_conversations        → AI Tutor chat sessions
ai_messages             → individual messages in a conversation
notes                   → AI-generated notes per topic/subject
pdf_documents           → uploaded PDF metadata
pdf_chunks              → text chunks for RAG retrieval
quiz_attempts           → quiz session per user
quiz_answers            → per-question answers within an attempt
topic_progress          → mastery level, completion %, last studied
user_activity_logs      → daily study activity for streak tracking
recommendations         → AI-generated recommendation records
recommendation_feedback → thumbs up/down on recommendations
platform_feedback       → feature-level student feedback (post-launch)
```

### 4.3 Alembic Migration
```bash
cd backend
alembic upgrade head       # apply all migrations
alembic current            # show current head (d4e8f2a1c9b0)
alembic revision --autogenerate -m "description"   # create new migration
```

---

## 5. AI Provider Integration

### 5.1 Provider Registry
`services/provider_registry.py` manages a priority-ordered list of AI providers:

```
Priority 1: Ollama (local — always attempted first)
Priority 2: OpenAI GPT-4o-mini
Priority 3: Google Gemini 1.5 Flash
Priority 4: Anthropic Claude 3 Haiku
Priority 5: Groq LLaMA 3
Priority 6: OpenRouter (fallback)
```

The registry selects the first provider that is configured and healthy.

### 5.2 Prompt Engineering Strategy
Each feature uses structured system prompts:

```python
system_prompt = f"""
You are an expert tutor for a {education_level} student.
Subject: {subject}
Topic: {topic}
Respond clearly and accurately. Format with markdown.
"""
```

### 5.3 Recommendation Engine
`recommendation_ai_service.py` uses a hybrid strategy:

```
Strategy: AI + TF-IDF + Feedback
1. Collect student data (quiz scores, topic gaps, activity logs)
2. TF-IDF scoring across topic corpus
3. AI prompt with student context → ranked recommendations
4. Feedback weighting (thumbs up/down adjusts future scores)
```

---

## 6. Document Processing — RAG Pipeline

```
PDF Upload → PyMuPDF text extraction → chunk split (512 tokens)
         → TF-IDF vectorisation → in-memory index stored in session
         → Student query → cosine similarity search → top-k chunks
         → Chunks injected into AI prompt as context
         → AI generates grounded answer
```

> [!NOTE]
> The current implementation uses an in-memory index rebuilt on each server restart. A persistent vector store (ChromaDB or pgvector) is planned for v2.1.

---

## 7. Authentication & Security

```
sequenceDiagram
  Student->>Frontend: POST /register {email, password}
  Frontend->>Backend: POST /api/v1/auth/register
  Backend->>DB: INSERT users (bcrypt hash)
  Backend-->>Frontend: {access_token, token_type}
  Frontend->>LocalStorage: store token

  Student->>Frontend: Any protected action
  Frontend->>Backend: GET/POST /api/v1/* + Bearer token
  Backend->>JWT: verify signature + expiry
  JWT-->>Backend: user_id
  Backend->>DB: query owned records (WHERE user_id = ?)
  Backend-->>Frontend: 200 response (user-scoped data)
```

**Key security properties:**
- Passwords hashed with bcrypt (cost factor 12)
- JWT signed with `SECRET_KEY` from environment
- All database queries scoped to `current_user.id`
- Cross-user data access returns `404`, not `403` (avoids enumeration)

---

## 8. Deployment Architecture

### 8.1 Target Configuration
```
Vercel (Frontend)        Render (Backend)         Render (DB — optional)
─────────────────        ─────────────────         ──────────────────────
Next.js build            FastAPI + Uvicorn          PostgreSQL 15
Edge CDN                 Docker or Python env       Automated backups
Env: NEXT_PUBLIC_API_URL Env: DATABASE_URL          Daily snapshots
     NEXTAUTH_SECRET          SECRET_KEY
                              OLLAMA_BASE_URL (or cloud keys)
```

### 8.2 `render.yaml` Blueprint
```yaml
services:
  - type: web
    name: learnify-backend
    runtime: python
    buildCommand: pip install -r requirements.txt && alembic upgrade head
    startCommand: uvicorn app.main:app --host 0.0.0.0 --port $PORT
    envVars:
      - key: ENVIRONMENT
        value: production
      - key: DATABASE_URL
        fromDatabase:
          name: learnify-db
          property: connectionString
```

### 8.3 Environment Variables Reference
| Variable | Required | Description |
|---|---|---|
| `DATABASE_URL` | Prod | PostgreSQL connection string |
| `SECRET_KEY` | Yes | JWT signing key (min 32 chars) |
| `ENVIRONMENT` | Yes | `development` or `production` |
| `OLLAMA_BASE_URL` | Local | `http://localhost:11434` |
| `OPENAI_API_KEY` | Optional | Enables OpenAI + Whisper STT |
| `GEMINI_API_KEY` | Optional | Enables Google Gemini |
| `ANTHROPIC_API_KEY` | Optional | Enables Claude |
| `CORS_ORIGINS` | Prod | Comma-separated allowed origins |
| `MAX_UPLOAD_SIZE` | Optional | Max file size in bytes (default 10MB) |
