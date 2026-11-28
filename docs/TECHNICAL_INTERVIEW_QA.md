# Learnify AI 2.0 — Technical Interview Q&A

### 1. Next.js, React & TypeScript
- **Q: How is the frontend structured and themed?**
  - **A**: Next.js 16 App Router (`client/src/app/`) with TypeScript 5 and Tailwind CSS 4. `ThemeProvider` and CSS variables in `globals.css` support Light, Dark, and Auto modes with Coral (`#FF6B5E`) as the single brand accent.
- **Q: How are API calls and JWT refresh handled?**
  - **A**: `client/src/lib/api.ts` configures an Axios instance with `NEXT_PUBLIC_API_URL`, injects `Authorization: Bearer <token>` from `useAuthStore` (Zustand), and normalizes error messages via `getApiErrorMessage`.

### 2. FastAPI, REST APIs & Security
- **Q: How is authentication and authorization implemented?**
  - **A**: `security.py` uses `passlib` (bcrypt) for passwords and `python-jose` (HS256) for 7-day access tokens and 30-day refresh tokens (stored hashed with SHA-256). `get_current_user` enforces `401` in `ENVIRONMENT=production`, `require_role("admin")` enforces RBAC, and all user resources filter by `user_id == current_user.id`.
- **Q: How do you prevent route shadowing in FastAPI?**
  - **A**: Static routes (e.g., `/api/v1/quizzes/attempts`, `/api/v1/quizzes/performance`) are registered before parameterized routes (`/api/v1/quizzes/{quiz_id}`) in `app/main.py` and `app/routers/questions.py`.

### 3. Database & Migrations
- **Q: How do you support both SQLite locally and PostgreSQL in production?**
  - **A**: SQLAlchemy 2.0 ORM models + Alembic (`d4e8f2a1c9b0`) read `DATABASE_URL` from Pydantic `Settings`. `backup_service.py` supports both `sqlite3.Connection.backup()` and `pg_dump` / `pg_restore`.

### 4. LLM Integration, RAG & Prompt Engineering
- **Q: How does multi-provider AI fallback work?**
  - **A**: `ProviderRegistry` (`provider_registry.py`) orders configured providers (OpenAI, Gemini, Claude, Groq, OpenRouter, Ollama). `ai_manager.py` short-circuits invalid credentials (`_INVALID_CREDENTIAL_PROVIDERS`), falls back to the next healthy provider, and returns `503` if none are available—never faking AI output.
- **Q: How does the PDF Assistant RAG pipeline prevent hallucinations?**
  - **A**: `document_service.py` extracts text with page numbers (`PyMuPDF`, `python-docx`, `python-pptx`), chunks it (`300` words, `50` overlap), retrieves top-k chunks via `search_similar_chunks`, and instructs the LLM to cite only the retrieved `Page X` numbers.
- **Q: How do you ensure math/chemistry accuracy in Problem Solver?**
  - **A**: `problem_solver_service.py` runs deterministic pre-verification using a safe AST math evaluator (`safe_eval_math_expr`, never `eval()`) and a chemical atom-balance checker (`verify_chemical_equation`) before returning the AI's step-by-step LaTeX explanation.

### 5. Deployment & Challenges Solved
- **Q: What was a key integration challenge you solved?**
  - **A**: During E2E UAT, `GET /api/v1/quizzes/attempts` was shadowed by `/{quiz_id}` on `quizzes_router`. Reordering `*v1_foundation_routers` before `questions.quizzes_router` in `main.py` resolved it cleanly and restored 18/18 E2E UAT passes.
