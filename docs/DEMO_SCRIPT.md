# Learnify AI 2.0 — Live Demo Script & Feature Checklist

## 1. Pre-Demo Environment Checklist
- **Frontend**: `http://localhost:3000` (Next.js 16, Coral `#FF6B5E` + Light/Dark/Auto themes)
- **Backend**: `http://localhost:8000` (FastAPI + Swagger `/docs`)
- **Database**: SQLite (`learnify2.db`, Alembic head `d4e8f2a1c9b0`) or PostgreSQL
- **AI Provider**: Local **Ollama** (`llama3.2:latest`) active offline/online, or any configured cloud key in `backend/.env`

---

## 2. Live 10-Step Student Journey Script
1. **Register / Log In** (`http://localhost:3000`): Create a demo student account (e.g., `demo_presenter@learnify.ai`) or sign in.
2. **Personalized Learning** (`/dashboard/personalized-learning`): Set education level (`High School`), learning goals, and preferred study hours.
3. **Universal AI Tutor 24/7** (`/dashboard/chat`): Ask *"Explain Newton's Second Law with a real-world example"* and show real-time SSE streaming.
4. **AI Notes Generator** (`/dashboard/notes`): Generate `Short revision notes` for *"Newton's Second Law"*, edit, and save.
5. **AI PDF Assistant** (`/dashboard/documents`): Upload a sample `.pdf` or `.txt`, open the **View & Search Pages** modal, and ask *"What is the main formula?"* to show verified `Page X` citations.
6. **AI Question Generator** (`/dashboard/questions`): Create a 5-question `Easy` `MCQ` quiz on *"Force & Motion"*, answer questions in One-by-One mode, and submit to view the evaluation report.
7. **AI Problem Solver** (`/dashboard/problem-solver`): Enter `25 * 48` (Mathematics) to show deterministic AST verification (`1200.0`) + step-by-step LaTeX solution, then ask a follow-up (*"Simpler Explanation"*).
8. **AI Study Planner** (`/dashboard/tasks`): Create a study task (*"Revise Optics"*), mark it completed, and note XP/task updates.
9. **Smart Progress Tracker** (`/dashboard/learning-brain`): Show real DB-backed KPIs, topic mastery levels, daily study hours chart, and quiz accuracy trend.
10. **AI Learning Recommendations** (`/recommendations`): Click **Refresh Recommendations**, show the 6 categories, verified external resources, and click **Start** or **Complete (+15 XP)**.

---

## 3. Feature Demonstration Checklist
| # | Feature | Problem Solved | Expected Output | Tech Involved | Status |
|---|---|---|---|---|---|
| 1 | **Universal AI Tutor 24/7** | Fragmented Q&A without context | Streaming Markdown/LaTeX answers | Next.js, FastAPI SSE, `ai_manager` | Completed |
| 2 | **Personalized Learning** | One-size-fits-all explanations | Saved education level & goals | Zustand, `/users/profile`, SQLAlchemy | Completed |
| 3 | **AI Study Planner** | Unstructured study schedules | Persistent tasks, completion & XP | `/tasks`, `StudyTask` | Completed |
| 4 | **AI Notes Generator** | Time-consuming note-taking | Structured Markdown notes | `/notes/generate`, `GeneratedNote` | Completed |
| 5 | **AI PDF Assistant** | Hard-to-search study PDFs | Page-cited RAG Q&A & summaries | PyMuPDF, `DocumentChunk`, RAG | Completed |
| 6 | **AI Question Generator** | Lack of adaptive practice | Timed quizzes + auto/AI grading | `/quizzes`, `QuizSession`, `TopicPerformance` | Completed |
| 7 | **AI Problem Solver** | Unverified step-by-step solutions | LaTeX steps + AST/atom balance | `/problems/solve`, `SolvedProblem` | Completed |
| 8 | **Voice & Image Learning** | Text-only accessibility barrier | Web Speech STT/TTS + image chat | Web Speech API, Whisper, Vision | Completed (Whisper needs `OPENAI_API_KEY`) |
| 9 | **Smart Progress Tracker** | No visibility into real mastery | Real charts & mastery levels | Recharts, `/analytics/smart-progress` | Completed |
| 10 | **AI Recommendations** | Uncertainty on what to study next | Categorized, verified next steps | `/recommendations`, URL validator | Completed |

---

## 4. Known Limitations & Backup Demo Plan
- **Known Limitations**:
  - Server-side `/api/v1/ai/voice/transcribe` (Whisper) returns `503` unless `OPENAI_API_KEY` is set (browser `SpeechRecognition` works without it in Chrome/Edge).
- **Backup Demo Plan (If Internet Fails)**:
  - **Local Ollama (`llama3.2:latest`)** runs 100% offline on `localhost:11434`—all AI Tutor, Notes, PDF RAG, Quiz, Problem Solver, and Progress Insights continue working without internet.
  - **If All AI Providers Are Offline**: Demonstrate deterministic features that require zero AI: Auth/RBAC, Study Planner CRUD, PDF upload/page viewer/in-doc search, Problem Solver AST math (`25 * 48`) & chemical atom-balance pre-checks, Smart Progress Tracker charts, and Rule-Based Fallback Recommendations.
