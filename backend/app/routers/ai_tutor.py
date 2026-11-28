"""
Learnify AI 2.0 - Universal AI Tutor (ChatGPT-Style) Router
Supports SSE Streaming, Vision Images, Document Attachments, Web Search, Regenerate, Rename, Feedback & Preferences.
"""
import os
import json
import shutil
from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.routers.auth import get_current_user
from app.models.user import User
from app.models.academic import Subject
from app.models.ai_learning import (
    AIConversation,
    AIMessage,
    AIMessageAttachment,
    AIUserPreferences,
    AIMessageFeedback,
    AIUsageLog,
    Document,
    DocumentChunk,
    GeneratedNote,
)
from app.schemas.ai_learning import (
    AIChatRequest,
    AIConversationCreate,
    AIConversationUpdate,
    AIMessageFeedbackRequest,
    AIUserPreferencesUpdate,
    WebSearchRequest,
    TeachMeStepRequest,
    TeachMeStepResponse,
    VoiceSynthesizeRequest,
    VoiceSynthesizeResponse
)
from app.services.ai_service import (
    is_openai_configured,
    check_user_rate_limit,
    call_universal_chat,
    stream_universal_chat,
    perform_web_search,
    evaluate_teach_me_step
)
from app.services.document_service import UPLOAD_DIR, extract_document_pages

router = APIRouter(prefix="/ai", tags=["Universal AI Tutor"])

ALLOWED_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
ALLOWED_DOC_EXTS = {".pdf", ".docx", ".doc", ".pptx", ".ppt", ".txt", ".md", ".csv"}
MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # 15 MB


def _build_edu_profile(db: Session, user: User) -> Optional[dict]:
    """Assemble adaptive learning context from student profile, LearningProfile weak topics, and feedback."""
    if not user.profile:
        return None
    p = user.profile
    weak_topics = []
    try:
        from app.models.learning_brain import LearningProfile
        lp = db.query(LearningProfile).filter(LearningProfile.user_id == user.id).first()
        if lp and lp.weak_topics_json:
            parsed = json.loads(lp.weak_topics_json)
            weak_topics = [w.get("topic") for w in parsed if isinstance(w, dict) and w.get("topic")]
    except Exception:
        pass

    recent_fb = []
    try:
        fbs = (
            db.query(AIMessageFeedback)
            .filter(AIMessageFeedback.user_id == user.id, AIMessageFeedback.feedback_type != "helpful")
            .order_by(AIMessageFeedback.created_at.desc())
            .limit(3)
            .all()
        )
        recent_fb = [f.feedback_type for f in fbs if f.feedback_type]
    except Exception:
        pass

    return {
        "education_category": getattr(p, "education_category", "High School"),
        "grade_or_class": getattr(p, "grade_or_class", None),
        "board": getattr(p, "board", None),
        "exam_name": getattr(p, "exam_name", None),
        "preparation_level": getattr(p, "preparation_level", "Intermediate"),
        "is_minor": bool(getattr(p, "is_minor", False)),
        "weak_topics": weak_topics,
        "recent_feedback": recent_fb,
    }


def _get_user_prefs_dict(db: Session, user_id: str) -> dict:
    prefs = db.query(AIUserPreferences).filter(AIUserPreferences.user_id == user_id).first()
    if not prefs:
        prefs = AIUserPreferences(user_id=user_id)
        db.add(prefs)
        db.commit()
        db.refresh(prefs)
    return {
        "preferred_length": prefs.preferred_length,
        "explanation_difficulty": prefs.explanation_difficulty,
        "preferred_language": prefs.preferred_language,
        "learning_style": prefs.learning_style,
        "response_tone": prefs.response_tone
    }


def _format_conversation(conv: AIConversation, include_messages: bool = False) -> dict:
    data = {
        "id": conv.id,
        "user_id": conv.user_id,
        "subject_id": conv.subject_id,
        "title": conv.title,
        "mode": conv.mode,
        "topic": conv.topic,
        "is_saved": bool(conv.is_saved),
        "teach_me_step": conv.teach_me_step,
        "teach_me_mastery": conv.teach_me_mastery,
        "created_at": conv.created_at,
        "updated_at": conv.updated_at
    }
    if include_messages:
        data["messages"] = [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "mode": m.mode,
                "image_url": m.image_url,
                "model_used": m.model_used,
                "token_count": m.token_count,
                "is_error": bool(m.is_error),
                "follow_up_suggestions": json.loads(m.follow_up_suggestions) if m.follow_up_suggestions else [],
                "attachments": [
                    {"id": a.id, "filename": a.filename, "file_type": a.file_type, "is_image": a.is_image}
                    for a in (m.attachments or [])
                ],
                "created_at": m.created_at
            }
            for m in (conv.messages or [])
        ]
    return data


def _prepare_chat_context(
    db: Session,
    user: User,
    data: AIChatRequest
):
    """Shared setup for both synchronous and streaming chat endpoints."""
    if not check_user_rate_limit(user.id):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please wait a moment before sending another message."
        )

    conv = None
    if data.conversation_id:
        conv = db.query(AIConversation).filter(
            AIConversation.id == data.conversation_id,
            AIConversation.user_id == user.id
        ).first()
        if not conv:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")

    if not conv:
        title = data.message.strip()[:48] + ("..." if len(data.message.strip()) > 48 else "")
        conv = AIConversation(
            user_id=user.id,
            subject_id=data.subject_id,
            title=title or "New Chat",
            mode=data.mode,
            topic=data.topic
        )
        db.add(conv)
        db.flush()

    # Handle editing a previous user message: truncate subsequent messages
    if data.edit_message_id:
        target_msg = db.query(AIMessage).filter(
            AIMessage.id == data.edit_message_id,
            AIMessage.conversation_id == conv.id
        ).first()
        if target_msg:
            later_msgs = db.query(AIMessage).filter(
                AIMessage.conversation_id == conv.id,
                AIMessage.created_at >= target_msg.created_at
            ).all()
            for lm in later_msgs:
                db.delete(lm)
            db.flush()

    user_msg = AIMessage(
        conversation_id=conv.id,
        role="user",
        content=data.message.strip(),
        mode=data.mode,
        image_url=data.image_url
    )
    db.add(user_msg)
    db.flush()

    # Link attachments & extract document/image context
    doc_excerpts = []
    image_paths = []
    if data.attachment_ids:
        atts = db.query(AIMessageAttachment).filter(
            AIMessageAttachment.id.in_(data.attachment_ids),
            AIMessageAttachment.user_id == user.id
        ).all()
        for a in atts:
            a.conversation_id = conv.id
            a.message_id = user_msg.id
            if a.is_image:
                image_paths.append((a.file_path, a.file_type))
            elif a.extracted_text:
                doc_excerpts.append(f"[{a.filename}]:\n{a.extracted_text[:4000]}")

    subject_name = None
    if conv.subject_id:
        sub = db.query(Subject).filter(Subject.id == conv.subject_id).first()
        if sub:
            subject_name = sub.name

    # Retrieve approved Educational Knowledge Base context only when approved docs exist
    from app.models.knowledge_base import KnowledgeDocument
    kb_hits = []
    has_kb_docs = db.query(KnowledgeDocument.id).filter(KnowledgeDocument.is_approved == True).first() is not None
    if has_kb_docs:
        from app.services.knowledge_rag_service import retrieve_approved_knowledge
        edu_level = getattr(user.profile, "education_category", None) if user.profile else None
        kb_hits = retrieve_approved_knowledge(db, data.message, education_level=edu_level, subject=subject_name, top_k=3)
        if kb_hits:
            kb_lines = [
                f"[Approved Source: {h['title']} | Page {h['page_number']} | Level: {h['education_level']}]:\n{h['excerpt']}"
                for h in kb_hits
            ]
            doc_excerpts.append(
                "APPROVED EDUCATIONAL KNOWLEDGE BASE (Cite source & page when used; clearly distinguish from general AI knowledge):\n"
                + "\n---\n".join(kb_lines)
            )

    web_context_str = None
    web_results = []
    if data.use_web_search:
        search_res = perform_web_search(data.message)
        if search_res["available"] and search_res["results"]:
            web_results = search_res["results"]
            web_context_str = "\n".join(
                f"- {r['title']} ({r['url']}): {r['snippet']}" for r in web_results
            )

    if data.use_memory:
        recent_msgs = list(
            reversed(
                db.query(AIMessage)
                .filter(AIMessage.conversation_id == conv.id)
                .order_by(AIMessage.created_at.desc())
                .limit(24)
                .all()
            )
        )
        history = [{"role": m.role, "content": m.content} for m in recent_msgs if not m.is_error]
    else:
        history = [{"role": "user", "content": data.message.strip()}]
    prefs = _get_user_prefs_dict(db, user.id) if data.use_memory else None
    doc_context = "\n\n".join(doc_excerpts) if doc_excerpts else None
    knowledge_sources = [
        {"title": h["title"], "source": h["source"], "page_number": h["page_number"], "education_level": h["education_level"]}
        for h in kb_hits
    ] if kb_hits else []

    return conv, user_msg, history, subject_name, prefs, doc_context, web_context_str, web_results, image_paths, knowledge_sources


# ==================== CONFIGURATION & STATUS ====================
@router.get("/status")
def get_ai_status(current_user: User = Depends(get_current_user)):
    """Check configured AI providers and local Ollama status (never exposes secret keys)."""
    from app.services.ai.provider_registry import provider_registry
    active = provider_registry.get_active_provider()
    providers = provider_registry.list_statuses()
    ollama_status = next((p for p in providers if p["id"] == "ollama"), {})
    return {
        "any_provider_configured": active is not None,
        "openai_configured": active is not None,
        "active_provider": active.id if active else None,
        "active_provider_name": active.name if active else None,
        "active_model": active.default_model() if active else None,
        "model": active.default_model() if active else settings.OPENAI_MODEL,
        "vision_model": settings.OPENAI_VISION_MODEL,
        "web_search_configured": bool((settings.TAVILY_API_KEY or "").strip()),
        "providers": providers,
        "ollama": ollama_status,
    }


@router.get("/admin/status")
def get_admin_ai_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Administrator-only AI Service Status Dashboard payload (never exposes API secrets)."""
    if (current_user.role or "").lower() != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrator access required.")

    from sqlalchemy import func
    from app.services.ai.provider_registry import provider_registry
    from app.services.ai.ai_manager import get_recent_errors, estimate_cost_usd, get_performance_summary

    active = provider_registry.get_active_provider()
    providers = provider_registry.list_statuses()

    # Aggregate token usage & estimated cost from AIUsageLog
    logs = db.query(
        AIUsageLog.model_used,
        func.count(AIUsageLog.id),
        func.coalesce(func.sum(AIUsageLog.prompt_tokens), 0),
        func.coalesce(func.sum(AIUsageLog.completion_tokens), 0),
        func.coalesce(func.sum(AIUsageLog.total_tokens), 0),
    ).group_by(AIUsageLog.model_used).all()

    total_requests = 0
    total_prompt = 0
    total_completion = 0
    total_tokens = 0
    estimated_cost = 0.0
    usage_by_model = []
    for model_name, req_count, p_tok, c_tok, t_tok in logs:
        cost = estimate_cost_usd(model_name, int(p_tok or 0), int(c_tok or 0))
        total_requests += int(req_count or 0)
        total_prompt += int(p_tok or 0)
        total_completion += int(c_tok or 0)
        total_tokens += int(t_tok or 0)
        estimated_cost += cost
        usage_by_model.append({
            "model": model_name,
            "requests": int(req_count or 0),
            "prompt_tokens": int(p_tok or 0),
            "completion_tokens": int(c_tok or 0),
            "total_tokens": int(t_tok or 0),
            "estimated_cost_usd": cost,
        })

    return {
        "any_provider_configured": active is not None,
        "active_provider": active.id if active else None,
        "active_provider_name": active.name if active else None,
        "active_model": active.default_model() if active else None,
        "providers": providers,
        "recent_errors": get_recent_errors(),
        "performance": get_performance_summary(),
        "usage": {
            "total_requests": total_requests,
            "prompt_tokens": total_prompt,
            "completion_tokens": total_completion,
            "total_tokens": total_tokens,
            "estimated_cost_usd": round(estimated_cost, 6),
            "by_model": usage_by_model,
        },
    }


@router.get("/health")
def ai_providers_health(current_user: User = Depends(get_current_user)):
    """Verify actual connectivity of configured AI providers before reporting any provider as active."""
    from app.services.ai.provider_registry import provider_registry
    verified = provider_registry.list_verified_statuses()
    active = next((p for p in verified if p.get("active")), None)
    return {
        "healthy": active is not None,
        "active_provider": active["id"] if active else None,
        "active_model": active["default_model"] if active else None,
        "providers": verified,
    }


@router.post("/admin/test-connection/{provider_id}")
def test_provider_connection(
    provider_id: str,
    current_user: User = Depends(get_current_user),
):
    """Administrator-only live connection test for a specific AI provider."""
    if (current_user.role or "").lower() != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrator access required.")

    from app.services.ai.provider_registry import provider_registry
    from app.services.ai.ai_manager import clear_invalid_provider
    provider = provider_registry.get(provider_id)
    if not provider:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Unknown provider '{provider_id}'.")

    result = provider.test_connection()
    if result.get("connected"):
        clear_invalid_provider(provider.id)
    return result


@router.get("/preferences")
def get_ai_preferences(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return _get_user_prefs_dict(db, current_user.id)


@router.put("/preferences")
def update_ai_preferences(
    data: AIUserPreferencesUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    prefs = db.query(AIUserPreferences).filter(AIUserPreferences.user_id == current_user.id).first()
    if not prefs:
        prefs = AIUserPreferences(user_id=current_user.id)
        db.add(prefs)
    for field, val in data.model_dump(exclude_unset=True).items():
        if val is not None:
            setattr(prefs, field, val)
    db.commit()
    db.refresh(prefs)
    return _get_user_prefs_dict(db, current_user.id)


# ==================== CONVERSATIONS CRUD ====================
@router.get("/conversations")
def get_user_conversations(
    search: Optional[str] = Query(None),
    saved_only: bool = Query(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    q = db.query(AIConversation).filter(AIConversation.user_id == current_user.id)
    if saved_only:
        q = q.filter(AIConversation.is_saved == True)
    if search:
        q = q.filter(AIConversation.title.ilike(f"%{search}%"))
    convs = q.order_by(AIConversation.updated_at.desc()).all()
    return [_format_conversation(c, include_messages=False) for c in convs]


@router.post("/conversations", status_code=status.HTTP_201_CREATED)
def create_conversation(
    data: AIConversationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    conv = AIConversation(
        user_id=current_user.id,
        title=data.title.strip() or "New Chat",
        mode=data.mode,
        subject_id=data.subject_id
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return _format_conversation(conv, include_messages=True)


@router.get("/conversations/{conversation_id}")
def get_conversation_details(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    conv = db.query(AIConversation).filter(
        AIConversation.id == conversation_id,
        AIConversation.user_id == current_user.id
    ).first()
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    return _format_conversation(conv, include_messages=True)


@router.patch("/conversations/{conversation_id}")
def update_conversation(
    conversation_id: str,
    data: AIConversationUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    conv = db.query(AIConversation).filter(
        AIConversation.id == conversation_id,
        AIConversation.user_id == current_user.id
    ).first()
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    if data.title is not None:
        conv.title = data.title.strip()
    if data.is_saved is not None:
        conv.is_saved = data.is_saved
    if data.mode is not None:
        conv.mode = data.mode
    db.commit()
    db.refresh(conv)
    return _format_conversation(conv, include_messages=False)


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    conv = db.query(AIConversation).filter(
        AIConversation.id == conversation_id,
        AIConversation.user_id == current_user.id
    ).first()
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    db.delete(conv)
    db.commit()
    return None


# ==================== CHAT & STREAMING ====================
@router.post("/chat")
def tutor_chat(
    data: AIChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Non-streaming Universal AI chat completion with real OpenAI SDK & usage logging."""
    if not (data.message or "").strip():
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Message cannot be empty.")
    conv, user_msg, history, subject_name, prefs, doc_context, web_context_str, web_results, image_paths, knowledge_sources = _prepare_chat_context(
        db, current_user, data
    )

    edu_profile = _build_edu_profile(db, current_user) if data.use_memory else None

    result = call_universal_chat(
        history=history,
        style=data.mode,
        subject_name=subject_name,
        preferences=prefs,
        document_context=doc_context,
        web_context=web_context_str,
        image_paths=image_paths,
        provider=data.provider,
        model=data.model,
        education_profile=edu_profile,
        response_mode=data.response_mode,
    )

    ai_msg = AIMessage(
        conversation_id=conv.id,
        role="assistant",
        content=result["content"],
        mode=data.mode,
        model_used=result["model_used"],
        prompt_tokens=result["prompt_tokens"],
        completion_tokens=result["completion_tokens"],
        token_count=result["total_tokens"],
        is_error=result["is_error"],
        follow_up_suggestions=json.dumps([])
    )
    db.add(ai_msg)
    db.add(AIUsageLog(
        user_id=current_user.id,
        conversation_id=conv.id,
        model_used=result["model_used"],
        prompt_tokens=result["prompt_tokens"],
        completion_tokens=result["completion_tokens"],
        total_tokens=result["total_tokens"],
        status=result["status"]
    ))
    conv.mode = data.mode
    conv.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(ai_msg)

    return {
        "conversation_id": conv.id,
        "message_id": ai_msg.id,
        "user_message_id": user_msg.id,
        "role": "assistant",
        "content": ai_msg.content,
        "mode": data.mode,
        "model_used": ai_msg.model_used,
        "is_error": ai_msg.is_error,
        "status": result["status"],
        "web_sources": web_results,
        "knowledge_sources": knowledge_sources,
        "follow_up_suggestions": [],
        "is_dev_mode": not is_openai_configured(),
        "created_at": ai_msg.created_at
    }


@router.post("/chat/stream")
def tutor_chat_stream(
    data: AIChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Real Server-Sent Events (SSE) streaming response from OpenAI SDK."""
    if not (data.message or "").strip():
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Message cannot be empty.")
    conv, user_msg, history, subject_name, prefs, doc_context, web_context_str, web_results, image_paths, knowledge_sources = _prepare_chat_context(
        db, current_user, data
    )
    db.commit()  # Commit user message & conversation before streaming

    edu_profile = _build_edu_profile(db, current_user) if data.use_memory else None

    def event_generator():
        yield f"data: {json.dumps({'type': 'meta', 'conversation_id': conv.id, 'user_message_id': user_msg.id, 'web_sources': web_results, 'knowledge_sources': knowledge_sources})}\n\n"
        full_content = []
        final_status = "success"
        model_used = settings.OPENAI_MODEL
        p_tok, c_tok, t_tok = 0, 0, 0
        is_err = False
        perf_meta: dict = {}

        for chunk in stream_universal_chat(
            history=history,
            style=data.mode,
            subject_name=subject_name,
            preferences=prefs,
            document_context=doc_context,
            web_context=web_context_str,
            image_paths=image_paths,
            provider=data.provider,
            model=data.model,
            education_profile=edu_profile,
            response_mode=data.response_mode,
        ):
            if chunk["type"] == "token":
                full_content.append(chunk["content"])
                yield f"data: {json.dumps(chunk)}\n\n"
            elif chunk["type"] == "done":
                model_used = chunk.get("model_used", model_used)
                p_tok = chunk.get("prompt_tokens", 0)
                c_tok = chunk.get("completion_tokens", 0)
                t_tok = chunk.get("total_tokens", 0)
                perf_meta = {
                    "ttft_ms": chunk.get("ttft_ms"),
                    "total_ms": chunk.get("total_ms"),
                    "tokens_per_sec": chunk.get("tokens_per_sec"),
                    "load_ms": chunk.get("load_ms"),
                }
            elif chunk["type"] == "error":
                is_err = True
                final_status = chunk.get("code", "error")
                full_content.append(f"⚠️ {chunk['message']}")
                yield f"data: {json.dumps(chunk)}\n\n"

        # Persist assistant message & usage log
        content_str = "".join(full_content)
        ai_msg = AIMessage(
            conversation_id=conv.id,
            role="assistant",
            content=content_str,
            mode=data.mode,
            model_used=model_used,
            prompt_tokens=p_tok,
            completion_tokens=c_tok,
            token_count=t_tok,
            is_error=is_err
        )
        db.add(ai_msg)
        db.add(AIUsageLog(
            user_id=current_user.id,
            conversation_id=conv.id,
            model_used=model_used,
            prompt_tokens=p_tok,
            completion_tokens=c_tok,
            total_tokens=t_tok,
            status=final_status
        ))
        conv.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(ai_msg)
        yield f"data: {json.dumps({'type': 'done', 'message_id': ai_msg.id, 'conversation_id': conv.id, 'model_used': model_used, 'total_tokens': t_tok, **perf_meta})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )


# ==================== REGENERATE, FEEDBACK, ATTACHMENTS, SEARCH ====================
@router.post("/messages/{message_id}/regenerate")
def regenerate_message(
    message_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Regenerate an assistant response based on conversation context up to that point."""
    target = db.query(AIMessage).join(AIConversation).filter(
        AIMessage.id == message_id,
        AIConversation.user_id == current_user.id
    ).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found.")

    conv = target.conversation
    msgs = db.query(AIMessage).filter(
        AIMessage.conversation_id == conv.id,
        AIMessage.created_at < target.created_at
    ).order_by(AIMessage.created_at.asc()).all()

    history = [{"role": m.role, "content": m.content} for m in msgs if not m.is_error]
    if not history:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No preceding user prompt found.")

    prefs = _get_user_prefs_dict(db, current_user.id)
    result = call_universal_chat(history=history, style=conv.mode, preferences=prefs)

    target.content = result["content"]
    target.model_used = result["model_used"]
    target.token_count = result["total_tokens"]
    target.is_error = result["is_error"]
    db.commit()
    db.refresh(target)

    return {
        "message_id": target.id,
        "content": target.content,
        "model_used": target.model_used,
        "is_error": target.is_error,
        "status": result["status"]
    }


@router.post("/messages/{message_id}/feedback")
def submit_message_feedback(
    message_id: str,
    data: AIMessageFeedbackRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    msg = db.query(AIMessage).join(AIConversation).filter(
        AIMessage.id == message_id,
        AIConversation.user_id == current_user.id
    ).first()
    if not msg:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found.")
    allowed_types = {"helpful", "not_helpful", "too_difficult", "too_simple", "incorrect", "more_examples"}
    fb_type = data.feedback_type if data.feedback_type in allowed_types else ("helpful" if data.rating >= 1 else "not_helpful")
    fb = AIMessageFeedback(
        message_id=msg.id,
        user_id=current_user.id,
        rating=data.rating,
        feedback_type=fb_type,
        comment=data.comment,
    )
    db.add(fb)
    db.commit()
    return {"status": "recorded", "message_id": msg.id, "rating": data.rating, "feedback_type": fb_type}


@router.post("/attachments/upload", status_code=status.HTTP_201_CREATED)
async def upload_chat_attachment(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload an image (PNG/JPG/JPEG/WEBP) or document (PDF/DOCX/PPTX/TXT/CSV) for chat context."""
    ext = os.path.splitext(file.filename or "")[1].lower()
    is_image = ext in ALLOWED_IMAGE_EXTS
    is_doc = ext in ALLOWED_DOC_EXTS
    if not is_image and not is_doc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext}'. Supported images: PNG, JPG, JPEG, WEBP. Documents: PDF, DOCX, PPTX, TXT, CSV."
        )

    user_dir = os.path.join(UPLOAD_DIR, current_user.id, "chat_attachments")
    os.makedirs(user_dir, exist_ok=True)
    safe_name = f"{int(datetime.now().timestamp())}_{os.path.basename(file.filename)}"
    file_path = os.path.join(user_dir, safe_name)

    with open(file_path, "wb") as buf:
        shutil.copyfileobj(file.file, buf)

    file_size = os.path.getsize(file_path)
    if file_size == 0:
        os.remove(file_path)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if file_size > MAX_UPLOAD_BYTES:
        os.remove(file_path)
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File exceeds 15MB limit.")

    if is_image:
        with open(file_path, "rb") as img_f:
            header = img_f.read(16)
        valid_png = header.startswith(b"\x89PNG\r\n\x1a\n")
        valid_jpeg = header.startswith(b"\xff\xd8\xff")
        valid_webp = len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP"
        if not (valid_png or valid_jpeg or valid_webp):
            os.remove(file_path)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or corrupted image file. Please upload a valid PNG, JPG, JPEG, or WEBP image."
            )

    extracted_text = None
    if is_doc:
        try:
            pages = extract_document_pages(file_path, ext)
            extracted_text = "\n\n".join(f"[Page {p['page']}]: {p['text']}" for p in pages)
        except Exception as e:
            extracted_text = f"(Document extraction failed: {str(e)[:80]})"

    att = AIMessageAttachment(
        user_id=current_user.id,
        filename=file.filename,
        file_type=ext.replace(".", ""),
        file_size=file_size,
        file_path=file_path,
        is_image=is_image,
        extracted_text=extracted_text
    )
    db.add(att)
    db.commit()
    db.refresh(att)

    return {
        "id": att.id,
        "filename": att.filename,
        "file_type": att.file_type,
        "file_size": att.file_size,
        "is_image": att.is_image,
        "has_extracted_text": bool(extracted_text)
    }


@router.delete("/attachments/{attachment_id}")
def delete_chat_attachment(
    attachment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete an uploaded chat attachment owned by the current user."""
    att = db.query(AIMessageAttachment).filter(
        AIMessageAttachment.id == attachment_id,
        AIMessageAttachment.user_id == current_user.id
    ).first()
    if not att:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachment not found.")

    if att.file_path and os.path.exists(att.file_path):
        try:
            os.remove(att.file_path)
        except OSError:
            pass

    db.delete(att)
    db.commit()
    return {"status": "deleted", "id": attachment_id}


@router.post("/search")
def web_search_endpoint(
    data: WebSearchRequest,
    current_user: User = Depends(get_current_user)
):
    return perform_web_search(data.query, data.max_results)


# ==================== TEACH ME & VOICE ENDPOINTS ====================
@router.post("/teach-me", response_model=TeachMeStepResponse)
def interactive_teach_me(
    data: TeachMeStepRequest,
    current_user: User = Depends(get_current_user)
):
    eval_result = evaluate_teach_me_step(data.subject, data.topic, data.current_step, data.student_response)
    return TeachMeStepResponse(
        conversation_id=data.conversation_id,
        current_step=data.current_step,
        next_step=eval_result["next_step"],
        stage_name=eval_result["stage_name"],
        content=f"Stage: {eval_result['stage_name']} — {eval_result.get('goal', '')}",
        score=eval_result["score"],
        passed=eval_result.get("passed", True),
        can_advance=eval_result.get("can_advance", True),
        feedback=eval_result.get("feedback")
    )


@router.post("/voice/transcribe")
async def voice_transcribe(
    audio: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    if not is_openai_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OpenAI API key is not configured for server-side Whisper transcription."
        )
    raw_audio = await audio.read()
    if not raw_audio:
        raise HTTPException(status_code=400, detail="Audio file is empty.")
    if len(raw_audio) > 25 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Audio file exceeds 25 MB limit.")

    import io
    from openai import OpenAI
    from app.core.config import settings

    buf = io.BytesIO(raw_audio)
    buf.name = audio.filename or "recording.webm"
    try:
        client = OpenAI(api_key=settings.OPENAI_API_KEY, timeout=30.0)
        transcript = client.audio.transcriptions.create(model="whisper-1", file=buf)
        text = getattr(transcript, "text", "") or ""
        return {"status": "transcribed", "transcribed_text": text.strip(), "language": "en"}
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Voice transcription failed: {str(exc)[:180]}",
        )


@router.post("/voice/synthesize", response_model=VoiceSynthesizeResponse)
def voice_synthesize(
    data: VoiceSynthesizeRequest,
    current_user: User = Depends(get_current_user)
):
    preview = data.text[:120] + "..." if len(data.text) > 120 else data.text
    return VoiceSynthesizeResponse(text=data.text, audio_format="browser_speech_synthesis", phonetic_preview=preview)


# ==================== AI PROBLEM SOLVER ====================
from pydantic import BaseModel as _SolverBaseModel


class ProblemSolveRequest(_SolverBaseModel):
    problem: str
    subject: str = "Mathematics"
    education_level: Optional[str] = None
    code_snippet: Optional[str] = None
    attachment_ids: List[str] = []
    document_id: Optional[str] = None
    follow_up_instruction: Optional[str] = None


class SaveSolutionNoteRequest(_SolverBaseModel):
    title: str
    subject: str = "Mathematics"
    content_markdown: str


@router.post("/solve")
def solve_problem_endpoint(
    data: ProblemSolveRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Solve Mathematics, Physics, Chemistry, Biology, or Programming problems step-by-step."""
    if not (data.problem or "").strip():
        raise HTTPException(status_code=422, detail="Problem description cannot be empty.")

    from app.services.problem_solver_service import solve_academic_problem

    edu_lvl = data.education_level or (
        getattr(current_user.profile, "education_category", "High School") if current_user.profile else "High School"
    )

    image_paths = []
    doc_excerpts = []
    if data.attachment_ids:
        atts = db.query(AIMessageAttachment).filter(
            AIMessageAttachment.id.in_(data.attachment_ids),
            AIMessageAttachment.user_id == current_user.id,
        ).all()
        for a in atts:
            if a.is_image:
                image_paths.append((a.file_path, a.file_type))
            elif a.extracted_text:
                doc_excerpts.append(f"[{a.filename}]: {a.extracted_text[:3000]}")

    if data.document_id:
        doc = db.query(Document).filter(Document.id == data.document_id, Document.user_id == current_user.id).first()
        if doc:
            chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).limit(4).all()
            if chunks:
                doc_excerpts.append("\n".join(f"(Page {c.page_number}) {c.content}" for c in chunks))

    res = solve_academic_problem(
        problem=data.problem.strip(),
        subject=data.subject,
        education_level=edu_lvl,
        code_snippet=data.code_snippet,
        document_context="\n\n".join(doc_excerpts) if doc_excerpts else None,
        image_paths=image_paths,
        follow_up_instruction=data.follow_up_instruction,
    )
    if res.get("is_error"):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=res.get("content", "AI provider unavailable."))

    return {
        "status": res["status"],
        "provider": res.get("provider"),
        "model_used": res.get("model_used"),
        "solution": res["content"],
        "verification": res["verification"],
    }


@router.post("/solve/save-note", status_code=status.HTTP_201_CREATED)
def save_solution_as_note(
    data: SaveSolutionNoteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    note = GeneratedNote(
        user_id=current_user.id,
        title=data.title.strip() or f"Solved: {data.subject}",
        style="Concept explanations",
        topic=data.subject,
        difficulty="Medium",
        content_markdown=data.content_markdown,
        tags=f"problem-solver,{data.subject.lower()}",
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return {"status": "saved", "note_id": note.id, "title": note.title}
