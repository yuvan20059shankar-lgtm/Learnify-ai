# Learnify AI 2.0 — API Reference

Base URL: `/api/v1` (Interactive docs available at `/docs` Swagger UI and `/redoc` ReDoc).
All protected endpoints require `Authorization: Bearer <access_token>`.

## 1. Health & Monitoring
| Method | Endpoint | Auth | Purpose | Responses |
|---|---|---|---|---|
| `GET` | `/api/v1/health` | Public | Liveness & DB connectivity check | `200` |
| `GET` | `/api/v1/ready` | Public | Readiness + active AI provider status | `200` |

## 2. Authentication & Profile
| Method | Endpoint | Auth | Purpose | Request / Response |
|---|---|---|---|---|
| `POST` | `/api/v1/auth/register` | Public | Register student account | `201` Token + user; `422` validation |
| `POST` | `/api/v1/auth/login` | Public | Authenticate with email & password | `200` Token; `401` invalid credentials |
| `POST` | `/api/v1/auth/refresh` | Public | Exchange refresh token | `200` Token; `401` invalid/revoked |
| `POST` | `/api/v1/auth/logout` | Bearer | Revoke refresh token | `200` |
| `GET` | `/api/v1/users/profile` | Bearer | Get student profile & preferences | `200` `StudentProfileOut` |
| `PUT` | `/api/v1/users/profile` | Bearer | Update education level, goals, study hours | `200` `StudentProfileOut` |

## 3. Universal AI Tutor & Voice/Image
| Method | Endpoint | Auth | Purpose | Responses |
|---|---|---|---|---|
| `POST` | `/api/v1/ai/chat` | Bearer | Send message (optional `conversation_id`, `attachment_ids`) | `200` AI reply; `503` no provider |
| `POST` | `/api/v1/ai/chat/stream` | Bearer | SSE token-by-token streaming response | `200` `text/event-stream` |
| `GET` | `/api/v1/ai/conversations` | Bearer | List user's conversations | `200` |
| `GET` | `/api/v1/ai/conversations/{id}` | Bearer | Get conversation messages | `200`; `404` |
| `DELETE` | `/api/v1/ai/conversations/{id}` | Bearer | Delete conversation | `200`/`204`; `404` |
| `POST` | `/api/v1/ai/attachments/upload` | Bearer | Upload image/doc attachment | `201`; `400` invalid file |
| `DELETE` | `/api/v1/ai/attachments/{id}` | Bearer | Delete attachment | `200`/`204`; `404` |
| `POST` | `/api/v1/ai/voice/transcribe` | Bearer | In-memory Whisper audio transcription | `200`; `400` empty; `503` no OpenAI key |
| `POST` | `/api/v1/ai/voice/synthesize` | Bearer | TTS metadata (`browser_speech_synthesis`) | `200` |
| `GET` | `/api/v1/ai/admin/status` | Admin | Provider status, latency, token usage & errors | `200`; `403` |

## 4. AI Study Planner & Notes Generator
| Method | Endpoint | Auth | Purpose | Responses |
|---|---|---|---|---|
| `GET` | `/api/v1/tasks` | Bearer | List study tasks | `200` |
| `POST` | `/api/v1/tasks` | Bearer | Create study task | `201` |
| `PATCH` | `/api/v1/tasks/{id}/complete` | Bearer | Mark task completed | `200`; `404` |
| `GET` | `/api/v1/notes` | Bearer | List generated notes | `200` |
| `POST` | `/api/v1/notes/generate` | Bearer | Generate AI study notes | `201`; `503` |
| `DELETE` | `/api/v1/notes/{id}` | Bearer | Delete note | `200`/`204`; `404` |

## 5. AI PDF Assistant
| Method | Endpoint | Auth | Purpose | Responses |
|---|---|---|---|---|
| `GET` | `/api/v1/documents` | Bearer | List user documents | `200` |
| `POST` | `/api/v1/documents/upload` | Bearer | Upload & index PDF/DOCX/PPTX/TXT | `201`; `400` |
| `GET` | `/api/v1/documents/{id}` | Bearer | Get document metadata | `200`; `404` |
| `GET` | `/api/v1/documents/{id}/status` | Bearer | Processing status & chunk count | `200`; `404` |
| `GET` | `/api/v1/documents/{id}/preview` | Bearer | Paginated extracted chunks | `200`; `404` |
| `GET` | `/api/v1/documents/{id}/search` | Bearer | Search within document (`?q=`) | `200`; `404` |
| `POST` | `/api/v1/documents/{id}/chat` | Bearer | Grounded RAG Q&A with page citations | `200`; `503` |
| `POST` | `/api/v1/documents/{id}/summarize` | Bearer | Summaries, key points, definitions, flashcards | `200`; `503` |
| `POST` | `/api/v1/documents/compare` | Bearer | Compare 2+ documents | `200`; `400`/`404` |
| `POST` | `/api/v1/documents/{id}/save-as-note` | Bearer | Save explanation to Notes Generator | `201` |
| `DELETE` | `/api/v1/documents/{id}` | Bearer | Delete document & file | `204`; `404` |

## 6. AI Question Generator & Quizzes
| Method | Endpoint | Auth | Purpose | Responses |
|---|---|---|---|---|
| `POST` | `/api/v1/questions/generate` | Bearer | Generate & persist AI questions | `201`; `503` |
| `POST` | `/api/v1/questions/{id}/improve` | Bearer | Explain, step-by-step, similar, harder/easier | `200`; `404`/`503` |
| `POST` | `/api/v1/quizzes` | Bearer | Create timed quiz (hides answers) | `201`; `503` |
| `GET` | `/api/v1/quizzes` | Bearer | List user's quizzes | `200` |
| `GET` | `/api/v1/quizzes/attempts` | Bearer | Paginated quiz attempts (`{total, items}`) | `200` |
| `GET` | `/api/v1/quizzes/performance` | Bearer | Aggregated score, accuracy, weak/strong topics | `200` |
| `GET` | `/api/v1/quizzes/{id}` | Bearer | Active quiz or submitted evaluation | `200`; `404` |
| `PATCH` | `/api/v1/quizzes/{id}/answers` | Bearer | Auto-save in-progress answers | `200`; `404` |
| `POST` | `/api/v1/quizzes/{id}/submit` | Bearer | Evaluate answers & update `TopicPerformance` | `200`; `404` |

## 7. AI Problem Solver
| Method | Endpoint | Auth | Purpose | Responses |
|---|---|---|---|---|
| `POST` | `/api/v1/problems/upload` | Bearer | Upload image/PDF/DOCX with OCR extraction | `201`; `400` |
| `POST` | `/api/v1/problems/solve` | Bearer | Solve step-by-step + AST/chemical verification | `200`; `422`/`503` |
| `POST` | `/api/v1/problems/follow-up` | Bearer | Simpler, alternative, similar, or custom follow-up | `200`; `404`/`503` |
| `GET` | `/api/v1/problems/history` | Bearer | Searchable recent solved problems (`?q=&subject=`) | `200` |
| `GET` | `/api/v1/problems/saved` | Bearer | List saved solutions | `200` |
| `POST` | `/api/v1/problems/save` | Bearer | Save solution / copy to Notes | `200`; `404` |
| `DELETE` | `/api/v1/problems/{id}` | Bearer | Delete solved problem | `204`; `404` |

## 8. Smart Progress Tracker, Recommendations & Feedback
| Method | Endpoint | Auth | Purpose | Responses |
|---|---|---|---|---|
| `GET` | `/api/v1/analytics/smart-progress` | Bearer | Real DB-backed progress, mastery & trends (`?days=&subject=`) | `200` |
| `POST` | `/api/v1/analytics/smart-progress/insights` | Bearer | AI-generated progress insights | `200`; `503` |
| `GET` | `/api/v1/recommendations` | Bearer | List active recommendations (`?category=&saved_only=`) | `200` |
| `POST` | `/api/v1/recommendations/generate` | Bearer | Generate AI or rule-based fallback recommendations | `200` |
| `POST` | `/api/v1/recommendations/{id}/save` | Bearer | Toggle saved bookmark | `200`; `404` |
| `POST` | `/api/v1/recommendations/{id}/dismiss` | Bearer | Dismiss recommendation | `200`; `404` |
| `POST` | `/api/v1/recommendations/{id}/complete` | Bearer | Mark completed (+15 XP) | `200`; `404` |
| `POST` | `/api/v1/recommendations/{id}/feedback` | Bearer | Record helpfulness & rating | `200`; `404` |
| `POST` | `/api/v1/feedback` | Bearer | Submit feedback for any of the 10 core features | `201`; `400` |
| `GET` | `/api/v1/feedback/mine` | Bearer | List user's own feedback | `200` |
| `GET` | `/api/v1/feedback/admin/analytics` | Admin | Privacy-safe DAU/MAU, usage & feedback summary | `200`; `403` |
| `GET` | `/api/v1/feedback/admin/backups` | Admin | Non-secret backup status history | `200`; `403` |
