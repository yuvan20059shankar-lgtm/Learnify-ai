# Learnify AI 2.0 — System Architecture

## 1. High-Level Architecture

Learnify AI 2.0 is a full-stack web application built with a **Next.js 16** frontend (`client/`), a **FastAPI** backend (`backend/`), and a **PostgreSQL / SQLite** relational database managed via **SQLAlchemy 2.0** and **Alembic**.

```mermaid
flowchart TD
    User["Student / Admin Browser"] -->|"HTTPS / REST & SSE"| FE["Next.js 16 Frontend (client/)"]
    FE -->|"Axios + JWT Bearer (/api/v1/*)"| API["FastAPI Backend (backend/app/main.py)"]
    API -->|"Auth & RBAC"| Auth["JWT + Bcrypt (auth.py / security.py)"]
    API -->|"ORM & Migrations"| DB["PostgreSQL + pgvector / SQLite"]
    API -->|"File Storage"| Uploads["Local / Volume Storage (backend/uploads/)"]
    API -->|"AI Manager + Fallback"| AI["Provider Registry"]
    AI -->|"Priority 1"| OpenAI["OpenAI"]
    AI -->|"Priority 2"| Gemini["Google Gemini"]
    AI -->|"Priority 3"| Claude["Anthropic Claude"]
    AI -->|"Priority 4"| Groq["Groq / OpenRouter"]
    AI -->|"Priority 5 (Local)"| Ollama["Ollama (localhost:11434)"]
```

## 2. Frontend Architecture (`client/`)
- **Framework**: Next.js 16 (App Router, Turbopack), React 19, TypeScript 5.
- **Styling & Theme**: Tailwind CSS 4 with CSS variables in `src/app/globals.css` supporting **Light**, **Dark**, and **Auto** themes. **Coral (`#FF6B5E`)** is the single brand accent colour.
- **State & Networking**:
  - `src/store/authStore.ts` (Zustand) manages user session, access token, refresh token, and auth modal state.
  - `src/lib/api.ts` (Axios) attaches `Authorization: Bearer <token>`, handles automatic token refresh, and normalizes API error messages.
- **Navigation**: `src/app/dashboard/layout.tsx` provides the persistent sidebar organizing the 10 core features plus `Send Feedback` (`FeedbackModal.tsx`).

## 3. Backend Architecture (`backend/`)
- **Framework**: FastAPI with modular routers mounted under `/api/v1/*` (and `/api/*` compatibility).
- **Middleware**: Request ID injection, latency logging (`X-Response-Time-Ms`), CORS (`BACKEND_CORS_ORIGINS`), and global validation/error handlers.
- **Services**: Business logic is separated into `app/services/` (`ai_manager.py`, `document_service.py`, `question_ai_service.py`, `problem_solver_service.py`, `progress_tracker_service.py`, `recommendation_ai_service.py`, `backup_service.py`).

## 4. Authentication Flow

```mermaid
sequenceDiagram
    participant C as Client (Next.js)
    participant A as FastAPI (/api/v1/auth)
    participant D as Database (users / refresh_tokens)
    C->>A: POST /auth/login (email, password)
    A->>D: Verify bcrypt hash
    A-->>C: access_token (7d) + refresh_token (30d)
    C->>A: GET /api/v1/analytics/smart-progress (Bearer token)
    A->>A: Decode JWT & verify user_id
    A-->>C: 200 OK (User-isolated data)
```

## 5. Document Processing & RAG Pipeline
1. **Upload & Validation**: `POST /api/v1/documents/upload` validates extension (`.pdf`, `.docx`, `.pptx`, `.txt`, `.md`) and size (`<= 25 MB`).
2. **Extraction**: `extract_document_pages` (PyMuPDF `fitz`, `python-docx`, `python-pptx`) extracts text while preserving page/slide numbers.
3. **Chunking & Embeddings**: `chunk_document_pages` splits text into overlapping chunks (`300` words, `50` overlap) and generates embeddings (`generate_embedding_vector`).
4. **Grounded Retrieval**: `POST /api/v1/documents/{id}/chat` retrieves top matching chunks (`search_similar_chunks`) and instructs the AI to cite only verified page numbers.

## 6. Deployment Architecture
- **Frontend**: Vercel (`vercel.json` -> `cd client && npm install && npm run build`), configured with `NEXT_PUBLIC_API_URL`.
- **Backend**: Render (`render.yaml`) or Docker (`backend/Dockerfile`) running `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 2` with `/api/v1/health` and `/api/v1/ready` probes.
- **Database**: Managed PostgreSQL (`learnify-ai-db` in `render.yaml` or `postgres:15` in `docker-compose.yml`).
