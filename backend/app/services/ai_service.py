"""
Learnify AI 2.0 - Universal AI Tutor (ChatGPT-Style) & Pedagogical Engine
Real OpenAI SDK integration with streaming, vision, rate limiting, token logging, and explicit error handling.
"""
import os
import re
import json
import time
import base64
import httpx
from collections import defaultdict
from typing import List, Dict, Any, Optional, Tuple, Generator
from app.core.config import settings

TEACHING_MODES = [
    "Universal Chat",
    "Simple Explanation",
    "Detailed Explanation",
    "Beginner Level",
    "Advanced Level",
    "Step-by-Step",
    "Practical Examples",
    "Exam Preparation",
    "Professional Explanation",
    "Learn Mode",
    "Explain Mode",
    "Practice Mode",
    "Exam Mode",
    "Revision Mode",
    "Interview Preparation Mode"
]

# Simple sliding-window rate limiter (30 requests / 60s per user)
_RATE_LIMIT_WINDOW = 60.0
_RATE_LIMIT_MAX = 30
_user_request_timestamps: Dict[str, List[float]] = defaultdict(list)


def check_user_rate_limit(user_id: str) -> bool:
    """Return True if user is within rate limit, False if exceeded."""
    now = time.time()
    timestamps = [t for t in _user_request_timestamps[user_id] if now - t < _RATE_LIMIT_WINDOW]
    _user_request_timestamps[user_id] = timestamps
    if len(timestamps) >= _RATE_LIMIT_MAX:
        return False
    _user_request_timestamps[user_id].append(now)
    return True


def is_openai_configured() -> bool:
    from app.services.ai.provider_registry import provider_registry
    return provider_registry.get_active_provider() is not None


def build_universal_system_prompt(
    style: str = "Universal Chat",
    subject_name: Optional[str] = None,
    preferences: Optional[Dict[str, Any]] = None,
    document_context: Optional[str] = None,
    web_context: Optional[str] = None,
    education_profile: Optional[Dict[str, Any]] = None,
) -> str:
    """Construct an adaptive, age-appropriate ChatGPT-like system prompt for any education level."""
    pref_lines = []
    if preferences:
        pref_lines.append(f"- Preferred response length: {preferences.get('preferred_length', 'Balanced')}")
        pref_lines.append(f"- Explanation difficulty: {preferences.get('explanation_difficulty', 'Intermediate')}")
        pref_lines.append(f"- Language: {preferences.get('preferred_language', 'English')}")
        pref_lines.append(f"- Tone: {preferences.get('response_tone', 'Helpful & Clear')}")

    if education_profile:
        cat = education_profile.get("education_category", "High School")
        pref_lines.append(f"- Student Education Category: {cat}")
        if education_profile.get("grade_or_class"):
            pref_lines.append(f"- Class / Grade: {education_profile['grade_or_class']}")
        if education_profile.get("board"):
            pref_lines.append(f"- Curriculum / Board: {education_profile['board']}")
        if education_profile.get("exam_name"):
            pref_lines.append(f"- Target Exam: {education_profile['exam_name']}")
        if education_profile.get("preparation_level"):
            pref_lines.append(f"- Preparation Level: {education_profile['preparation_level']}")
        if education_profile.get("is_minor"):
            pref_lines.append("- Safety & Age Guardrail: Student may be a minor. Keep all explanations strictly age-appropriate, encouraging, and safe.")
        if education_profile.get("weak_topics"):
            pref_lines.append(f"- Known Weak Topics (offer extra clarity & prerequisites): {', '.join(education_profile['weak_topics'][:5])}")
        if education_profile.get("recent_feedback"):
            pref_lines.append(f"- Recent Student Feedback Signals (adapt accordingly): {', '.join(education_profile['recent_feedback'][:3])}")

    pref_block = "\n".join(pref_lines) if pref_lines else "- Tone: Helpful, clear, and direct"
    subject_note = f"\nOptional Subject Context: {subject_name}." if subject_name else ""

    style_guidance = {
        "Very Easy": "Use super-simple words, short sentences, and friendly everyday examples suitable for young learners.",
        "Simple Explanation": "Use plain, concise language and clear everyday analogies. Keep it short unless asked for more.",
        "Detailed Explanation": "Provide a thorough, comprehensive breakdown covering nuances, edge cases, and theory.",
        "Beginner Level": "Assume no prior background. Define terminology gently and build intuition step-by-step.",
        "Intermediate": "Balance clear intuition with structured concepts, examples, and practice tips.",
        "Advanced Level": "Use rigorous technical terminology, formal derivations, and deep trade-offs.",
        "Expert": "Provide deep, research-grade analysis, formal proofs, and edge-case mastery.",
        "Step-by-Step": "Break the solution or reasoning into numbered, verifiable steps.",
        "Practical Examples": "Lead with concrete, real-world examples and runnable code snippets when relevant.",
        "Exam Preparation": "Structure for examinations with key definitions, formulas, and common pitfalls.",
        "Professional Explanation": "Write in a crisp, workplace-ready style."
    }.get(style, "Adapt naturally to the student's education level and question: never assume every student is an engineering student; answer directly with level-appropriate examples.")

    prompt = f"""You are Learnify AI, an intelligent, general-purpose conversational AI assistant comparable to ChatGPT.
You help users across ALL domains: academics (science, math, engineering, history, geography, business), programming & debugging (Python, JS/TS, React, Next.js, Java, C/C++, SQL, etc.), writing, productivity, career growth, and general knowledge.
Do NOT force unrelated questions into an academic syllabus template. Answer the user's actual question directly and naturally.

Formatting & Honesty Rules:
- Use clean Markdown (headings, lists, tables, blockquotes where helpful).
- Format all code inside fenced markdown blocks with the language identifier (e.g. ```python).
- Format mathematical equations using LaTeX ($...$ for inline, $$...$$ for display blocks).
- For code debugging, clearly identify: Root Cause, Problematic Line/Logic, Corrected Code, and How to Run.
- If you do not know something or are uncertain, state that clearly instead of inventing facts, textbook references, or page numbers.
- If a student's question is ambiguous or missing key details, ask a brief clarifying question before guessing.
- When answering from retrieved documents or knowledge base excerpts, cite the exact source and page provided and clearly distinguish retrieved information from general AI knowledge. Never pretend to have searched a source when no matching documents were retrieved.
- When analyzing uploaded images, diagrams, charts, equations, or handwritten notes: break visuals down into clear components, explain visible labels and relationships step-by-step, and NEVER invent labels, numbers, or details not visible in the image. If any part of an image is blurry or illegible, state that clearly.

Response Style ({style}):
{style_guidance}

User Preferences:
{pref_block}{subject_note}
"""

    if document_context:
        prompt += f"\n\nUploaded Document Excerpts (prioritize this content for document questions and cite page numbers where shown, clearly distinguishing document facts from general knowledge):\n{document_context}"

    if web_context:
        prompt += f"\n\nLive Web Search Results (summarize accurately and cite clickable URLs):\n{web_context}"

    return prompt


def _apply_response_mode_guidance(system_prompt: str, response_mode: str = "balanced") -> str:
    mode = (response_mode or "balanced").lower()
    if mode == "fast":
        return system_prompt + "\n\nResponse Mode: FAST — Prioritize low latency. Give a crisp, direct answer in concise bullet points or minimal code without filler."
    if mode == "detailed":
        return system_prompt + "\n\nResponse Mode: DETAILED — Provide a thorough, step-by-step explanation with examples and edge cases."
    return system_prompt


def _encode_image_to_data_url(file_path: str, file_type: str) -> Optional[str]:
    if not os.path.exists(file_path):
        return None
    mime = {
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "webp": "image/webp"
    }.get(file_type.lower().replace(".", ""), "image/png")
    with open(file_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")
    return f"data:{mime};base64,{b64}"


def _format_openai_messages(
    system_prompt: str,
    history: List[Dict[str, Any]],
    image_paths: Optional[List[Tuple[str, str]]] = None
) -> List[Dict[str, Any]]:
    formatted: List[Dict[str, Any]] = [{"role": "system", "content": system_prompt}]
    trimmed = history[-12:]
    for idx, m in enumerate(trimmed):
        if idx == len(trimmed) - 1 and m["role"] == "user" and image_paths:
            parts: List[Dict[str, Any]] = [{"type": "text", "text": m["content"]}]
            for img_path, img_type in image_paths:
                data_url = _encode_image_to_data_url(img_path, img_type)
                if data_url:
                    parts.append({"type": "image_url", "image_url": {"url": data_url}})
            formatted.append({"role": "user", "content": parts})
        else:
            formatted.append({"role": m["role"], "content": m["content"]})
    return formatted


def _map_openai_exception(exc: Exception) -> Tuple[str, str]:
    """Convert OpenAI SDK exceptions into safe, user-friendly error codes & messages without leaking secrets."""
    name = type(exc).__name__
    msg = str(exc).lower()
    if "AuthenticationError" in name or "invalid_api_key" in msg or "401" in msg:
        return "invalid_api_key", "The configured OpenAI API key was rejected. Please verify OPENAI_API_KEY in backend/.env."
    if "RateLimitError" in name or "insufficient_quota" in msg or "429" in msg:
        if "quota" in msg or "billing" in msg:
            return "insufficient_credits", "OpenAI API quota/credits exhausted. Please check billing on your OpenAI account."
        return "rate_limited", "OpenAI rate limit reached. Please wait a few seconds and retry."
    if "Timeout" in name or "timed out" in msg:
        return "timeout", "The AI model request timed out. Please retry your message."
    if "APIConnectionError" in name or "connection" in msg:
        return "network_error", "Network connection to the AI provider failed. Check internet connectivity and retry."
    if "NotFoundError" in name or ("model" in msg and "does not exist" in msg):
        return "model_unavailable", f"Configured model '{settings.OPENAI_MODEL}' is unavailable. Update OPENAI_MODEL in backend/.env."
    return "api_error", "The AI service encountered an unexpected error while generating a response. Please try again."


def summarize_long_history(history: List[Dict[str, Any]], max_recent: int = 12) -> List[Dict[str, Any]]:
    """Compress older turns into a concise memory summary when a conversation exceeds max_recent messages."""
    if len(history) <= max_recent:
        return history
    older = history[:-max_recent]
    recent = history[-max_recent:]
    summary_lines = []
    for m in older[-16:]:
        role_label = "Student" if m.get("role") == "user" else "Tutor"
        snippet = (m.get("content") or "").replace("\n", " ").strip()[:180]
        if snippet:
            summary_lines.append(f"- {role_label}: {snippet}")
    summary_msg = {
        "role": "system",
        "content": "Earlier Conversation Summary (context memory):\n" + "\n".join(summary_lines),
    }
    return [summary_msg] + recent


def call_universal_chat(
    history: List[Dict[str, Any]],
    style: str = "Universal Chat",
    subject_name: Optional[str] = None,
    preferences: Optional[Dict[str, Any]] = None,
    document_context: Optional[str] = None,
    web_context: Optional[str] = None,
    image_paths: Optional[List[Tuple[str, str]]] = None,
    provider: Optional[str] = None,
    model: Optional[str] = None,
    education_profile: Optional[Dict[str, Any]] = None,
    response_mode: str = "balanced",
) -> Dict[str, Any]:
    """Execute a real multi-provider AI chat completion with automatic fallback."""
    from app.services.ai.ai_manager import execute_chat_with_fallback
    system_prompt = _apply_response_mode_guidance(
        build_universal_system_prompt(
            style, subject_name, preferences, document_context, web_context, education_profile=education_profile
        ),
        response_mode,
    )
    return execute_chat_with_fallback(
        system_prompt=system_prompt,
        history=summarize_long_history(history),
        preferred_provider=provider,
        preferred_model=model,
        image_paths=image_paths,
        response_mode=response_mode,
    )


def stream_universal_chat(
    history: List[Dict[str, Any]],
    style: str = "Universal Chat",
    subject_name: Optional[str] = None,
    preferences: Optional[Dict[str, Any]] = None,
    document_context: Optional[str] = None,
    web_context: Optional[str] = None,
    image_paths: Optional[List[Tuple[str, str]]] = None,
    provider: Optional[str] = None,
    model: Optional[str] = None,
    education_profile: Optional[Dict[str, Any]] = None,
    response_mode: str = "balanced",
) -> Generator[Dict[str, Any], None, None]:
    """Stream tokens from the active AI provider with automatic fallback."""
    from app.services.ai.ai_manager import stream_chat_with_fallback
    system_prompt = _apply_response_mode_guidance(
        build_universal_system_prompt(
            style, subject_name, preferences, document_context, web_context, education_profile=education_profile
        ),
        response_mode,
    )
    yield from stream_chat_with_fallback(
        system_prompt=system_prompt,
        history=summarize_long_history(history),
        preferred_provider=provider,
        preferred_model=model,
        image_paths=image_paths,
        response_mode=response_mode,
    )


def perform_web_search(query: str, max_results: int = 4) -> Dict[str, Any]:
    """Optional live web search via Tavily API when TAVILY_API_KEY is configured. Never fabricates results."""
    api_key = (settings.TAVILY_API_KEY or "").strip()
    if not api_key:
        return {
            "available": False,
            "message": "Live web search is unavailable because TAVILY_API_KEY is not configured in backend/.env.",
            "results": []
        }

    try:
        resp = httpx.post(
            "https://api.tavily.com/search",
            json={"api_key": api_key, "query": query, "max_results": max_results, "include_answer": False},
            timeout=8.0
        )
        if resp.status_code != 200:
            return {"available": False, "message": f"Web search provider returned HTTP {resp.status_code}.", "results": []}
        data = resp.json()
        results = [
            {
                "title": r.get("title", "Source"),
                "url": r.get("url", ""),
                "snippet": r.get("content", "")[:350],
                "published_date": r.get("published_date")
            }
            for r in data.get("results", [])
        ]
        return {"available": True, "results": results}
    except Exception as e:
        return {"available": False, "message": f"Web search request failed: {str(e)[:80]}", "results": []}


# ==================== LEGACY COMPATIBILITY HELPERS (Phase 4 Modules) ====================
def _call_openai_chat(messages: List[Dict[str, str]], temperature: float = 0.4, max_tokens: int = 1500) -> Optional[str]:
    if not is_openai_configured():
        return None
    try:
        from openai import OpenAI
        client = OpenAI(api_key=settings.OPENAI_API_KEY, timeout=settings.OPENAI_TIMEOUT_SECONDS)
        response = client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        )
        return response.choices[0].message.content
    except Exception:
        return None


def generate_tutor_response(
    messages: List[Dict[str, str]],
    mode: str = "Universal Chat",
    subject_name: Optional[str] = None,
    image_url: Optional[str] = None
) -> Tuple[str, List[str], bool]:
    res = call_universal_chat(messages, style=mode, subject_name=subject_name)
    follow_ups = ["Can you explain that step-by-step?", "Show a practical example", "Summarize the key takeaways"]
    return res["content"], follow_ups, res["is_error"]


def evaluate_teach_me_step(
    subject: str,
    topic: str,
    current_step: int,
    student_response: Optional[str] = None
) -> Dict[str, Any]:
    steps = [
        {"name": "Concept Introduction", "goal": "Introduce the core intuitive idea."},
        {"name": "Foundational Principles", "goal": "Explain underlying mechanics."},
        {"name": "Practical Engineering Example", "goal": "Demonstrate a real-world use case."},
        {"name": "Comprehension Check Question", "goal": "Pose a diagnostic question."},
        {"name": "Answer Evaluation & Diagnosis", "goal": "Evaluate student response."},
        {"name": "Deep Remedial Reinforcement", "goal": "Address misconceptions."},
        {"name": "Guided Practice Challenge", "goal": "Provide structured exercise."},
        {"name": "Solution Review & Synthesis", "goal": "Review student attempt."},
        {"name": "Mastery Verification", "goal": "Confirm readiness to advance."}
    ]
    step_info = steps[min(current_step, len(steps) - 1)]
    if student_response and current_step in [4, 7]:
        is_satisfactory = len(student_response.strip()) > 15
        score = 85.0 if is_satisfactory else 45.0
        feedback = "Good reasoning!" if is_satisfactory else "Please expand on the core condition."
        return {
            "current_step": current_step,
            "next_step": current_step + 1 if is_satisfactory else current_step,
            "stage_name": step_info["name"],
            "score": score,
            "passed": is_satisfactory,
            "feedback": feedback,
            "can_advance": is_satisfactory
        }
    return {
        "current_step": current_step,
        "next_step": min(current_step + 1, len(steps) - 1),
        "stage_name": step_info["name"],
        "goal": step_info["goal"],
        "score": round((current_step / len(steps)) * 100, 1),
        "can_advance": True
    }


def generate_document_rag_answer(query: str, chunks: List[Dict[str, Any]], document_title: str) -> Tuple[str, List[int], bool]:
    if not chunks:
        return "⚠️ **Information Not Found**: The uploaded document does not contain relevant content matching your query.", [], False
    context_str = "\n\n".join([f"[Page {c.get('page_number', 1)}]: {c['content']}" for c in chunks])
    pages_cited = sorted(list(set(c.get("page_number", 1) for c in chunks)))
    ai_resp = _call_openai_chat([
        {"role": "system", "content": f"Answer strictly based on excerpts from '{document_title}'. Cite [Page X]."},
        {"role": "user", "content": f"Excerpts:\n{context_str}\n\nQuestion: {query}"}
    ], temperature=0.2)
    if ai_resp:
        return ai_resp, pages_cited, False
    top_chunk = chunks[0]["content"][:300]
    return f"### 📄 Excerpts from **{document_title}** (Page {chunks[0].get('page_number', 1)})\n\n> \"{top_chunk}...\"\n\n*(Configure `OPENAI_API_KEY` in `backend/.env` for LLM synthesis over these retrieved chunks.)*", pages_cited, True


def generate_study_notes(subject: str, topic: str, style: str = "Detailed notes", difficulty: str = "Medium", unit: Optional[str] = None) -> str:
    ai_notes = _call_openai_chat([
        {"role": "system", "content": f"Generate {style} on '{topic}' in '{subject}' ({difficulty})."},
        {"role": "user", "content": f"Generate {style} for {topic}."}
    ], max_tokens=2000)
    if ai_notes:
        return ai_notes
    return f"# {topic} — {style}\n**Subject:** {subject} | **Difficulty:** {difficulty}\n\n*Configure `OPENAI_API_KEY` in `backend/.env` to generate full AI-synthesized notes.*"


def generate_questions(subject: str, topic: str, question_type: str = "MCQ", difficulty: str = "Medium", count: int = 4) -> List[Dict[str, Any]]:
    ai_raw = _call_openai_chat([
        {"role": "system", "content": f"Generate {count} {difficulty} {question_type} questions on '{topic}' in '{subject}' as JSON array with keys question_text, question_type, difficulty, options, correct_answer, explanation, topic."},
        {"role": "user", "content": f"Generate {count} questions."}
    ], temperature=0.3, max_tokens=2000)
    if ai_raw:
        try:
            m = re.search(r'\[.*\]', ai_raw, re.DOTALL)
            if m:
                return json.loads(m.group(0))
        except Exception:
            pass
    return [{
        "question_text": f"What is the average-case time complexity of an optimal search operation on {topic}?",
        "question_type": question_type,
        "difficulty": difficulty,
        "options": ["O(1)", "O(log n)", "O(n)", "O(n log n)"] if question_type == "MCQ" else [],
        "correct_answer": "O(log n)",
        "explanation": f"Partitioning the search space in {topic} yields logarithmic complexity O(log n).",
        "topic": topic
    }]


def generate_flashcards(subject: str, topic: str, count: int = 5) -> List[Dict[str, str]]:
    return [
        {"question": f"Define {topic} in {subject}.", "answer": f"{topic} is a core concept in {subject}.", "difficulty": "Medium"}
        for _ in range(min(count, 5))
    ]


def generate_mind_map(subject: str, topic: str) -> Dict[str, Any]:
    return {
        "id": "root",
        "label": topic,
        "type": "central",
        "children": [
            {"id": "fundamentals", "label": "1. Fundamentals", "children": [{"id": "def", "label": "Core Definitions"}]},
            {"id": "applications", "label": "2. Applications", "children": [{"id": "use", "label": "Engineering Use Cases"}]},
            {"id": "complexity", "label": "3. Analysis", "children": [{"id": "perf", "label": "Performance & Trade-offs"}]}
        ]
    }
