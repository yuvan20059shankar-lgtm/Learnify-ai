"""
Learnify AI - Real AI Notes Generator, Improvement & PDF Export Service
Uses configured AI providers via ai_manager. Never fabricates hardcoded notes or citations.
"""
import re
from typing import Any, Dict, List, Optional
import fitz  # PyMuPDF
from app.services.ai.ai_manager import execute_chat_with_fallback


NOTE_STYLE_GUIDES = {
    "Short revision notes": "Keep concise and scannable with bullet points, key formulas, and quick takeaways.",
    "Short notes": "Keep concise and scannable with bullet points and key takeaways.",
    "Detailed study notes": "Provide comprehensive, thorough explanations with clear sections, examples, and practice questions.",
    "Detailed notes": "Provide comprehensive, thorough explanations with clear sections and examples.",
    "Beginner-friendly notes": "Use simple everyday language, relatable analogies, and step-by-step explanations.",
    "Exam-oriented notes": "Focus on high-yield definitions, key formulas, common exam pitfalls, and practice questions.",
    "Chapter-wise notes": "Structure like a complete chapter guide with logical progression from basics to applications.",
    "Point-wise notes": "Format primarily as clean, numbered/bulleted points for fast reading.",
    "Definition-based notes": "Highlight formal definitions, key terms, and concise explanations.",
    "Concept explanations": "Focus on deep intuition, how/why concepts work, and worked examples.",
    "Quick last-minute revision notes": "Ultra-compact cheat-sheet format: formulas, key facts, and rapid-recall bullets.",
}

IMPROVE_ACTION_PROMPTS = {
    "simplify": "Rewrite these study notes in simpler, beginner-friendly language while preserving accuracy.",
    "expand": "Expand these study notes with deeper explanations, edge cases, and clearer reasoning.",
    "add_examples": "Enhance these study notes by adding concrete, level-appropriate worked examples.",
    "explain_terms": "Add a clear 'Important Terms & Definitions' glossary explaining difficult terms in these notes.",
    "summarize": "Create a concise executive summary and key-takeaways section at the top of these notes.",
    "highlight": "Highlight the most important exam/core points using bolding and callout bullets.",
    "to_table": "Convert suitable narrative comparisons or lists in these notes into clean Markdown tables.",
    "revision_material": "Append a rapid revision checklist and 5 practice questions with answers at the end.",
}


def generate_ai_study_notes(
    subject: str,
    topic: str,
    style: str = "Detailed study notes",
    difficulty: str = "Medium",
    education_level: str = "High School",
    unit: Optional[str] = None,
    question: Optional[str] = None,
    document_pages: Optional[List[Dict[str, Any]]] = None,
    document_name: Optional[str] = None,
    syllabus_context: Optional[str] = None,
    conversation_excerpt: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate structured Markdown study notes using the real configured AI provider."""
    style_desc = NOTE_STYLE_GUIDES.get(style, "Create clear, well-structured Markdown study notes.")

    source_blocks: List[str] = []
    if syllabus_context:
        source_blocks.append(f"[Syllabus Context]:\n{syllabus_context[:2500]}")
    if conversation_excerpt:
        source_blocks.append(f"[Previous AI Tutor Conversation (User-Permitted)]:\n{conversation_excerpt[:3000]}")
    if document_pages:
        page_lines = [f"(Page {p['page']}) {p['text'][:1200]}" for p in document_pages[:8]]
        source_blocks.append(
            f"[Uploaded Document: {document_name or 'Document'} — Verified Page Excerpts]:\n"
            + "\n---\n".join(page_lines)
        )

    source_text = "\n\n".join(source_blocks)
    citation_rule = (
        "When using the Uploaded Document excerpts above, cite ONLY the verified page numbers shown (e.g. 'Source: <doc>, p. X'), "
        "and clearly separate document-derived facts from any additional AI explanations. Never invent page numbers or references."
        if document_pages
        else "Do not invent textbook references or page numbers."
    )

    system_prompt = f"""You are Learnify AI, an expert educational note-maker adapting to a {education_level} student.
Note Style: {style} — {style_desc}
Difficulty: {difficulty}
{citation_rule}

Include ONLY the sections relevant to the topic:
- Topic Title (# Heading)
- Introduction
- Important Definitions
- Key Concepts & Detailed Explanations
- Worked Examples
- Important Formulas / Markdown Tables (where useful)
- Advantages & Disadvantages (where relevant)
- Key Takeaways
- Practice Questions
"""

    target_prompt = (
        f"Subject: {subject}\nTopic: {topic}\n"
        + (f"Unit/Chapter: {unit}\n" if unit else "")
        + (f"Specific Question to Answer in Notes: {question}\n" if question else "")
        + (f"\nReference Materials:\n{source_text}\n" if source_text else "")
        + "\nGenerate clean, well-formatted Markdown study notes now."
    )

    return execute_chat_with_fallback(
        system_prompt=system_prompt,
        history=[{"role": "user", "content": target_prompt}],
    )


def improve_ai_study_note(
    content_markdown: str,
    action: str,
    education_level: str = "High School",
) -> Dict[str, Any]:
    """Improve existing notes using a real AI provider."""
    instruction = IMPROVE_ACTION_PROMPTS.get(action)
    if not instruction:
        raise ValueError(f"Unsupported improvement action: {action}")

    system_prompt = (
        f"You are Learnify AI helping a {education_level} student improve their study notes. "
        f"Task: {instruction} Return clean Markdown only."
    )
    return execute_chat_with_fallback(
        system_prompt=system_prompt,
        history=[{"role": "user", "content": content_markdown[:12000]}],
    )


def export_note_to_pdf_bytes(title: str, markdown_text: str) -> bytes:
    """Render Markdown note text into a clean multi-page A4 PDF using PyMuPDF."""
    doc = fitz.open()
    plain = re.sub(r"[#`*>$]", "", markdown_text or "")
    lines = [title, "=" * min(60, len(title)), ""] + plain.splitlines()

    page = doc.new_page(width=595, height=842)
    y = 50
    line_height = 14
    max_y = 792

    for raw_line in lines:
        wrapped = [raw_line[i : i + 88] for i in range(0, max(1, len(raw_line)), 88)]
        for segment in wrapped:
            if y > max_y:
                page = doc.new_page(width=595, height=842)
                y = 50
            page.insert_text((45, y), segment, fontsize=10.5)
            y += line_height

    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes
