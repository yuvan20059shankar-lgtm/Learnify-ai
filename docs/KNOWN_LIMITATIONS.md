# Known Limitations — Learnify AI 2.0

> Last updated: November 2026 | Version: 2.0.0

This document lists known limitations, workarounds, and planned improvements for Learnify AI 2.0. It is maintained alongside the codebase and updated after each release audit.

---

## 1. AI Provider Limitations

### 1.1 Ollama (Local — Active)
| # | Limitation | Severity | Workaround |
|---|---|---|---|
| L-01 | Ollama must be running locally on port 11434 before the backend starts | High | Start Ollama before `uvicorn` |
| L-02 | `llama3.2` model must be pulled before first use (`ollama pull llama3.2`) | High | Pull once at setup time |
| L-03 | Response quality depends on hardware (RAM, GPU) | Medium | Use GPU-enabled machine for best performance |
| L-04 | Streaming responses may lag on low-end hardware | Low | Reduce `max_tokens` in `backend/.env` |

### 1.2 Cloud Providers (OpenAI, Gemini, Claude, Groq, OpenRouter — Inactive)
| # | Limitation | Severity | Workaround |
|---|---|---|---|
| L-05 | Cloud providers require API keys in `backend/.env` | High | Add `OPENAI_API_KEY`, `GEMINI_API_KEY`, etc. |
| L-06 | No API keys configured in the current environment | High | Development uses Ollama only |
| L-07 | Usage costs apply for cloud providers | Medium | Monitor token usage via AI Status page |

---

## 2. Voice & Image Learning

| # | Limitation | Severity | Workaround |
|---|---|---|---|
| L-08 | Server-side Speech-to-Text (Whisper API) requires `OPENAI_API_KEY` | High | Configure OpenAI key or use browser-native Web Speech API |
| L-09 | Browser-native STT only supports languages available in the browser's speech engine | Medium | Use Chrome/Edge for best language coverage |
| L-10 | Image OCR quality depends on image resolution and contrast | Medium | Upload clear, high-resolution images |
| L-11 | PDF text extraction fails on scanned PDFs without embedded text layer | Medium | Use OCR-enabled PDFs or re-upload as searchable PDF |

---

## 3. Database

| # | Limitation | Severity | Workaround |
|---|---|---|---|
| L-12 | Current development database is SQLite (`learnify2.db`) | Medium | Switch to PostgreSQL for production (set `DATABASE_URL` in `.env`) |
| L-13 | SQLite does not support concurrent writes under heavy load | Medium | Use PostgreSQL in multi-user production environments |
| L-14 | Alembic migrations are run manually (`alembic upgrade head`) | Low | Automate in deployment pipeline (Render start command) |

---

## 4. Authentication & Security

| # | Limitation | Severity | Workaround |
|---|---|---|---|
| L-15 | Development mode returns a demo user when no token is provided (dev convenience) | High | Ensure `ENVIRONMENT=production` in production deployment |
| L-16 | JWT tokens do not support revocation (stateless) | Medium | Set a short `ACCESS_TOKEN_EXPIRE_MINUTES` (default: 60) |
| L-17 | Password reset via email is not implemented | Medium | Admin must manually reset passwords in the database |
| L-18 | No OAuth/SSO integration (Google, GitHub) | Low | Planned for v2.1 |

---

## 5. File Storage

| # | Limitation | Severity | Workaround |
|---|---|---|---|
| L-19 | Uploaded files are stored on the local filesystem (`backend/uploads/`) | High | Configure cloud storage (S3, GCS) for production |
| L-20 | No automatic cleanup of orphaned uploaded files | Low | Run `scripts/cleanup_uploads.py` periodically (not yet implemented) |
| L-21 | Maximum upload size is 10 MB per file | Medium | Increase `MAX_UPLOAD_SIZE` in `backend/.env` |

---

## 6. PDF Assistant (RAG)

| # | Limitation | Severity | Workaround |
|---|---|---|---|
| L-22 | RAG uses in-memory vector search; index is rebuilt on each server restart | Medium | Persist embeddings to a vector database (e.g. ChromaDB) in v2.1 |
| L-23 | Only the first 50 pages of large PDFs are processed for performance | Low | Increase `PDF_MAX_PAGES` in config |
| L-24 | Embedding quality depends on the AI provider | Low | Use a dedicated embedding model for better accuracy |

---

## 7. Progress Tracker & Analytics

| # | Limitation | Severity | Workaround |
|---|---|---|---|
| L-25 | Study streak resets if the backend server is offline at midnight | Low | Ensure server uptime or implement client-side backup |
| L-26 | Weekly activity chart shows UTC dates; display is not localised | Low | Add timezone support in v2.1 |

---

## 8. Deployment

| # | Limitation | Severity | Workaround |
|---|---|---|---|
| L-27 | Frontend environment variable `NEXT_PUBLIC_API_URL` must be set at build time | High | Set in Vercel project settings before deployment |
| L-28 | No CI/CD pipeline configured (manual deploy) | Medium | Add GitHub Actions workflow in v2.1 |
| L-29 | Render free tier sleeps after 15 minutes of inactivity | Medium | Upgrade to paid tier or use a cron ping |

---

## 9. Testing

| # | Limitation | Severity | Workaround |
|---|---|---|---|
| L-30 | `test_multi_provider_ai.py::test_ollama_local_provider_streaming` hits live Ollama; mock target needs updating | Low | Ensure Ollama is running before the test suite |
| L-31 | No end-to-end browser test suite (Playwright/Cypress) | Medium | Planned for v2.1 |
| L-32 | Frontend TypeScript build passes but no unit tests for React components | Low | Add Jest + React Testing Library in v2.1 |

---

## 10. Planned Improvements (v2.1)

- PostgreSQL as default database
- Cloud file storage (AWS S3 or GCS)
- OAuth login (Google, GitHub)
- Persistent vector embeddings (ChromaDB)
- Email-based password reset
- CI/CD pipeline (GitHub Actions)
- End-to-end browser tests (Playwright)
- Timezone-aware analytics
- Mobile-responsive PWA support
