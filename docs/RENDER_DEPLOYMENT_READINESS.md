# Learnify AI 2.0 — Render Deployment Readiness Audit & Guide

> **Document Type**: Technical Deployment Readiness Audit & Operational Runbook  
> **Target Cloud Host**: Render (Web Service + Managed PostgreSQL)  
> **Audit Date**: November 28, 2026  
> **Platform Version**: Learnify AI 2.0.0 (Production-Staged)  
> **Engine**: FastAPI 0.111+ | Python 3.11.10 | SQLAlchemy 2.0 | PostgreSQL 15+  
> **Audit Status**: **VERIFIED & READY FOR RENDER LINKING**

---

## 1. Executive Summary

A comprehensive pre-deployment readiness audit was conducted on the Learnify AI 2.0 repository. All configuration files, database migration pipelines, Python dependency declarations, and entry points have been verified.

### Key Deployment Findings:
- **FastAPI Entry Point**: `backend/app/main.py:app`
- **Working / Root Directory**: `backend` (configured in root `render.yaml`)
- **Python Version**: **3.11.10** (declared in `backend/.python-version` and `render.yaml`)
- **Production Build Command**: `pip install --upgrade pip && pip install -r requirements.txt`
- **Production Start Command**: `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 2`
- **Health Check Endpoint**: `/api/v1/health` (HTTP 200, unauthenticated)
- **Database Driver Fixed**: `psycopg2-binary>=2.9.9` added to `requirements.txt` for native PostgreSQL compatibility.
- **Dialect Normalization Added**: Pydantic `DATABASE_URL` validator auto-normalizes Render's `postgres://` prefix to `postgresql+psycopg2://`.
- **CORS Parser Hardened**: `BACKEND_CORS_ORIGINS` validator now accepts either JSON arrays or comma-separated strings.

---

## 2. Technical Audit Details

### 2.1 Backend Directory Location
- **Full Local Path**: `d:\projects\Learnify-ai-main (1)\Learnify-ai-main\backend`
- **Repository Relative Path**: `backend/`
- **Structure Inside Backend**:
  ```
  backend/
  ├── app/
  │   ├── main.py              # Application entry point (app = FastAPI(...))
  │   ├── core/
  │   │   ├── config.py        # Settings with CORS and DB URL normalizers
  │   │   ├── database.py      # SQLAlchemy engine (PostgreSQL + SQLite fallback)
  │   │   └── security.py      # JWT & bcrypt password hashing
  │   ├── models/              # 80 SQLAlchemy declarative tables
  │   ├── routers/             # 40 modular routers (226 endpoints)
  │   ├── services/            # AI providers, backup service, RAG engine
  │   └── schemas/             # Pydantic request & response models
  ├── alembic/                 # Database migrations (Head: d4e8f2a1c9b0)
  ├── scripts/                 # backup.py, restore.py, generate_report_pdf.py
  ├── tests/                   # 29 test files (104 automated tests)
  ├── requirements.txt         # Production dependencies
  ├── .python-version          # Declares 3.11.10
  └── alembic.ini              # Migration configuration
  ```

### 2.2 Application Entry Point
- **File**: `app/main.py`
- **Instance**: `app`
- **ASGI Server Target**: `app.main:app`
- **Protocol**: HTTP/1.1 & WebSocket via Uvicorn ASGI

### 2.3 Python Runtime Specification
- **Verified Version**: `Python 3.11.10`
- **Local Active Version**: `Python 3.11.17`
- **Configuration**:
  - `backend/.python-version` set to `3.11.10`
  - `render.yaml` environment variable `PYTHON_VERSION: 3.11.10`

### 2.4 Dependencies Audit (`backend/requirements.txt`)
All 21 production dependencies are audited and declared:
```txt
fastapi>=0.115.0
uvicorn[standard]>=0.32.0
pydantic>=2.10.0
pydantic-settings>=2.6.0
email-validator>=2.2.0
sqlalchemy>=2.0.36
psycopg2-binary>=2.9.9
alembic>=1.14.0
python-jose[cryptography]>=3.3.0
passlib[bcrypt]>=1.7.4
bcrypt>=4.2.0
python-multipart>=0.0.18
httpx>=0.28.0
openai>=1.50.0
scikit-learn>=1.5.0
pandas>=2.2.0
numpy>=2.0.0
pymupdf>=1.25.0
python-docx>=1.1.2
python-pptx>=1.0.2
pytest>=8.3.0
```

---

## 3. Render Infrastructure-As-Code Blueprint (`render.yaml`)

The verified, production-ready `render.yaml` at the project root:

```yaml
services:
  - type: web
    name: learnify-ai-backend
    runtime: python
    rootDir: backend
    buildCommand: pip install --upgrade pip && pip install -r requirements.txt
    startCommand: alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 2
    healthCheckPath: /api/v1/health
    envVars:
      - key: PYTHON_VERSION
        value: 3.11.10
      - key: ENVIRONMENT
        value: production
      - key: LOG_LEVEL
        value: INFO
      - key: SECRET_KEY
        generateValue: true
      - key: DATABASE_URL
        fromDatabase:
          name: learnify-ai-db
          property: connectionString
      - key: BACKEND_CORS_ORIGINS
        sync: false
      - key: OPENAI_API_KEY
        sync: false
      - key: GEMINI_API_KEY
        sync: false
      - key: ANTHROPIC_API_KEY
        sync: false
      - key: GROQ_API_KEY
        sync: false
      - key: OPENROUTER_API_KEY
        sync: false

databases:
  - name: learnify-ai-db
    databaseName: learnify_ai
    user: learnify_user
    plan: free
```

---

## 4. Environment Variables Reference

| Variable Name | Required? | Source on Render | Purpose & Format |
|---|:---:|---|---|
| `ENVIRONMENT` | **Yes** | Hardcoded `production` in blueprint | Enables production CORS, disables regex, enforces secret keys |
| `LOG_LEVEL` | **Yes** | Hardcoded `INFO` in blueprint | Logging granularity |
| `PYTHON_VERSION` | **Yes** | Hardcoded `3.11.10` in blueprint | Ensures Render uses Python 3.11 |
| `SECRET_KEY` | **Yes** | `generateValue: true` | Render auto-generates a secure 256-bit cryptographic key |
| `DATABASE_URL` | **Yes** | `fromDatabase: learnify-ai-db` | Connection string automatically injected from linked PostgreSQL |
| `PORT` | **Yes** | Render system-injected (e.g. 10000) | Port bound by Uvicorn via `--port $PORT` |
| `BACKEND_CORS_ORIGINS` | **Yes** | Prompted / Render Dashboard | Allowed frontend origins, e.g. `["https://learnify-ai.vercel.app"]` or comma-separated |
| `OPENAI_API_KEY` | Optional | User Dashboard setting | Enables cloud OpenAI and Whisper STT fallback |
| `GEMINI_API_KEY` | Optional | User Dashboard setting | Enables Google Gemini 2.0 Flash fallback |
| `ANTHROPIC_API_KEY` | Optional | User Dashboard setting | Enables Claude 3.5 Sonnet fallback |
| `GROQ_API_KEY` | Optional | User Dashboard setting | Enables fast Groq LLaMA 3.3 fallback |
| `OPENROUTER_API_KEY`| Optional | User Dashboard setting | Enables OpenRouter gateway |

> [!NOTE]
> All cloud AI keys have `sync: false`, preventing them from being overwritten or exposed across environments.

---

## 5. Database Requirements & Migration Verification

### 5.1 Engine Compatibility
- Render provisions **PostgreSQL 15+**.
- SQLAlchemy engine in `backend/app/core/database.py` includes connection pooling parameters (`pool_pre_ping=True`, `pool_size=10`, `max_overflow=20`) when targeting PostgreSQL.
- `ensure_pgvector_extension()` executes `CREATE EXTENSION IF NOT EXISTS vector` automatically on PostgreSQL startup.

### 5.2 Migration Execution
- **Tool**: Alembic
- **Current Head**: `d4e8f2a1c9b0` (80 tables across identity, learning brain, academic intelligence, career, examination, and notes).
- **Automated Execution**: The start command `alembic upgrade head && ...` ensures that every time Render spins up or redeploys a container, all database migrations are applied automatically before the web server begins receiving traffic.

---

## 6. CORS & Network Security Verification

- **Middleware**: FastAPI `CORSMiddleware` in `backend/app/main.py`.
- **Production Mode Behavior**:
  - When `ENVIRONMENT=production`, `allow_origin_regex` is deactivated (`None`).
  - Only origins explicitly listed in `BACKEND_CORS_ORIGINS` are accepted.
  - Pydantic Settings accepts either:
    1. JSON Array: `["https://learnify-ai.vercel.app", "https://learnify.ai"]`
    2. Comma-separated string: `https://learnify-ai.vercel.app, https://learnify.ai`
- **Default Warning**: If a default development secret key is used in production, the application logs a critical warning.

---

## 7. Current Deployment Blockers

The following items are **external account dependencies** that require manual user action:

1. **Unversioned Local Directory**:
   The current project directory is not yet initialized as a git repository (`.git` does not exist). Render builds directly from GitHub or GitLab.
2. **Render Account Linkage**:
   The user must link their GitHub account to Render and create a new **Blueprint** project.
3. **Cloud AI Key Provisioning**:
   Local Ollama (`http://localhost:11434`) is accessible only on the local machine. On Render, at least one cloud API key (`OPENAI_API_KEY`, `GEMINI_API_KEY`, or `GROQ_API_KEY`) is recommended in the environment settings so that cloud AI requests succeed.

---

## 8. Exact Manual Steps Remaining for Launch

Follow these exact steps to complete the Render deployment:

### Step 1: Initialize Git and Push to GitHub
Open your terminal and run:
```bash
cd "d:\projects\Learnify-ai-main (1)\Learnify-ai-main"
git init
git add .
git commit -m "feat: Learnify AI 2.0 Render deployment ready"
git branch -M main
git remote add origin https://github.com/<YOUR_GITHUB_USERNAME>/learnify-ai.git
git push -u origin main
```

### Step 2: Create Render Blueprint Service
1. Navigate to the [Render Dashboard](https://dashboard.render.com).
2. Click the **New +** button in the top navigation bar.
3. Select **Blueprint**.
4. Choose your `learnify-ai` repository.
5. Render will automatically detect `render.yaml` and display two resources to be created:
   - **learnify-ai-backend** (Web Service, Python)
   - **learnify-ai-db** (PostgreSQL Database, Free tier)
6. Click **Apply**.

### Step 3: Populate Cloud Environment Variables in Render
In the Render Web Service settings for `learnify-ai-backend`:
1. Under **Environment**, supply:
   - `BACKEND_CORS_ORIGINS`: `["https://<YOUR_FRONTEND>.vercel.app"]`
   - `OPENAI_API_KEY`: Your OpenAI key (`sk-...`) or `GEMINI_API_KEY`
2. Save changes. Render will automatically trigger a build.

### Step 4: Verify Deployment
Once the deployment finishes:
1. Visit `https://learnify-ai-backend.onrender.com/api/v1/health`
   Expected response:
   ```json
   {
     "status": "healthy",
     "database": "connected",
     "environment": "production",
     "version": "2.0.0"
   }
   ```
2. Visit `https://learnify-ai-backend.onrender.com/docs` to test the interactive Swagger documentation.

---
*Report certified by Senior DevOps Engineer & Cloud Architect on November 28, 2026.*
