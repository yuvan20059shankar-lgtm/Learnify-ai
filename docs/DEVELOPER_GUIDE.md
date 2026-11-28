# Learnify AI 2.0 — Developer Guide

## 1. Project Folder Structure
- `backend/app/core/`: `config.py` (Pydantic `Settings`), `database.py` (SQLAlchemy engine/session), `security.py` (bcrypt, JWT).
- `backend/app/models/`: SQLAlchemy ORM models (`user.py`, `student_profile.py`, `academic.py`, `ai_learning.py`, `learning_brain.py`, `quiz.py`).
- `backend/app/routers/`: FastAPI routers mounted at `/api/v1/*`.
- `backend/app/services/`: Business logic, RAG, AI provider registry (`services/ai/`), and backup service.
- `client/src/app/`: Next.js App Router pages (Coral `#FF6B5E` + Light/Dark/Auto themes).
- `client/src/lib/api.ts`: Centralized Axios client with JWT + refresh interceptor.

## 2. Adding a New AI Provider
1. Create `backend/app/services/ai/<provider>_provider.py` subclassing `BaseAIProvider` (`base_provider.py`).
2. Implement `is_configured()`, `default_model()`, `chat()`, `stream_chat()`, and `test_connection()`.
3. Register the provider in `ProviderRegistry.__init__()` inside `backend/app/services/ai/provider_registry.py`.
4. Add its API key and model env vars to `backend/app/core/config.py` and `backend/.env.example`.

## 3. Database Migration Workflow
```bash
cd backend
.\.venv\Scripts\python.exe -m alembic revision --autogenerate -m "add_new_column"
.\.venv\Scripts\python.exe -m alembic upgrade head
```

## 4. Running Locally & Debugging
- **Backend**: `cd backend && .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000`
- **Frontend**: `cd client && npm run dev` (ensure `NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1` in `client/.env.local`).
- **Common Errors**:
  - `503 AI provider unavailable`: Set at least one API key in `backend/.env` or start local Ollama (`ollama serve` + `ollama pull llama3.2`).
  - `401 Unauthorized` in production: Ensure `Authorization: Bearer <token>` is sent; `ENVIRONMENT=production` disables the dev demo fallback.
