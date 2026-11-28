"""
Learnify AI - Educational Knowledge Base RAG & Evaluation Service
Pipeline: Upload -> Extract -> Clean -> Chunk -> Embed -> Vector Store -> Semantic Retrieval -> Cited Answer
"""
import hashlib
import json
import logging
import math
import re
import time
from functools import lru_cache
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

logger = logging.getLogger("learnify.knowledge")

from app.core.database import SessionLocal
from app.models.knowledge_base import KnowledgeDocument, KnowledgeChunk, EvaluationResult
from app.services.document_service import extract_document_pages, clean_text


def chunk_pages(pages: List[Dict[str, Any]], chunk_size: int = 750, overlap: int = 120) -> List[Dict[str, Any]]:
    """Split extracted pages into overlapping semantic chunks while preserving page numbers."""
    chunks: List[Dict[str, Any]] = []
    idx = 0
    for page_obj in pages:
        page_num = page_obj.get("page", 1)
        text = clean_text(page_obj.get("text", ""))
        if not text:
            continue
        start = 0
        while start < len(text):
            end = min(len(text), start + chunk_size)
            slice_text = text[start:end].strip()
            if slice_text:
                chunks.append({
                    "chunk_index": idx,
                    "page_number": page_num,
                    "content": slice_text,
                })
                idx += 1
            if end >= len(text):
                break
            start = max(0, end - overlap)
    return chunks


@lru_cache(maxsize=2048)
def generate_embedding(text: str, dim: int = 128) -> List[float]:
    """
    Generate a normalized semantic embedding vector.
    Uses deterministic hashed unigram+bigram projection so vector search works reliably
    in both offline/local and cloud environments without external dependency failures.
    """
    vec = [0.0] * dim
    tokens = re.findall(r"[a-z0-9]+", (text or "").lower())
    if not tokens:
        return vec

    features = list(tokens) + [f"{tokens[i]}_{tokens[i+1]}" for i in range(len(tokens) - 1)]
    for feat in features:
        digest = hashlib.sha256(feat.encode("utf-8")).digest()
        bucket = int.from_bytes(digest[:2], "big") % dim
        sign = 1.0 if (digest[2] & 1) == 0 else -1.0
        vec[bucket] += sign

    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]


def cosine_similarity(a: List[float], b: List[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def ingest_knowledge_document(doc_id: str) -> None:
    """Background task: extract, clean, chunk, embed, and index an uploaded KnowledgeDocument."""
    db = SessionLocal()
    try:
        doc = db.query(KnowledgeDocument).filter(KnowledgeDocument.id == doc_id).first()
        if not doc:
            return
        doc.indexing_status = "processing"
        doc.error_message = None
        db.commit()

        pages = extract_document_pages(doc.file_path, doc.file_type)
        if not pages:
            doc.indexing_status = "failed"
            doc.error_message = "No readable text could be extracted from the uploaded file."
            db.commit()
            return

        doc.total_pages = len(pages)
        chunks = chunk_pages(pages)
        db.query(KnowledgeChunk).filter(KnowledgeChunk.document_id == doc.id).delete()

        for c in chunks:
            emb = generate_embedding(c["content"])
            db.add(KnowledgeChunk(
                document_id=doc.id,
                chunk_index=c["chunk_index"],
                page_number=c["page_number"],
                content=c["content"],
                embedding_json=json.dumps(emb),
            ))

        doc.chunk_count = len(chunks)
        doc.indexing_status = "indexed"
        db.commit()
        logger.info("Indexed knowledge document id=%s chunks=%d pages=%d", doc.id, len(chunks), doc.total_pages)
    except Exception as exc:
        logger.exception("Failed to index knowledge document id=%s", doc_id)
        try:
            doc = db.query(KnowledgeDocument).filter(KnowledgeDocument.id == doc_id).first()
            if doc:
                doc.indexing_status = "failed"
                doc.error_message = str(exc)[:400]
                db.commit()
        except Exception:
            pass
    finally:
        db.close()


def retrieve_approved_knowledge(
    db: Session,
    query: str,
    education_level: Optional[str] = None,
    subject: Optional[str] = None,
    chapter: Optional[str] = None,
    difficulty_level: Optional[str] = None,
    top_k: int = 4,
    min_score: float = 0.12,
) -> List[Dict[str, Any]]:
    """
    Semantic retrieval over APPROVED & INDEXED KnowledgeDocuments ONLY.
    Unapproved documents are strictly excluded.
    """
    t0 = time.perf_counter()
    q = (
        db.query(KnowledgeChunk, KnowledgeDocument)
        .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
        .filter(
            KnowledgeDocument.is_approved.is_(True),
            KnowledgeDocument.indexing_status == "indexed",
        )
    )
    if subject:
        q = q.filter(KnowledgeDocument.subject.ilike(f"%{subject}%"))
    if chapter:
        q = q.filter(KnowledgeDocument.chapter.ilike(f"%{chapter}%"))
    if difficulty_level:
        q = q.filter(KnowledgeDocument.difficulty_level == difficulty_level)

    rows = q.all()
    if not rows:
        return []

    query_vec = generate_embedding(query)
    query_terms = set(re.findall(r"[a-z0-9]+", (query or "").lower()))

    scored: List[Dict[str, Any]] = []
    for chunk, doc in rows:
        try:
            emb = json.loads(chunk.embedding_json)
        except Exception:
            continue
        sim = cosine_similarity(query_vec, emb)
        chunk_terms = set(re.findall(r"[a-z0-9]+", chunk.content.lower()))
        overlap_ratio = len(query_terms & chunk_terms) / max(1, len(query_terms))
        level_boost = 0.05 if (education_level and doc.education_level.lower() == education_level.lower()) else 0.0
        final_score = round(0.7 * sim + 0.3 * overlap_ratio + level_boost, 4)

        if final_score >= min_score:
            scored.append({
                "document_id": doc.id,
                "title": doc.title,
                "subject": doc.subject,
                "topic": doc.topic,
                "chapter": doc.chapter,
                "difficulty_level": doc.difficulty_level,
                "education_level": doc.education_level,
                "source": doc.source or doc.filename,
                "page_number": chunk.page_number,
                "score": final_score,
                "excerpt": chunk.content,
            })

    scored.sort(key=lambda x: x["score"], reverse=True)
    results = scored[:top_k]
    logger.info("Knowledge retrieval query_len=%d hits=%d latency_ms=%.2f", len(query or ""), len(results), (time.perf_counter() - t0) * 1000.0)
    return results


EVALUATION_DATASET: List[Dict[str, str]] = [
    {"level": "Primary education", "subject": "Mathematics", "difficulty": "Very Easy", "type": "Numerical", "question": "What is 15 + 27?", "expected_keyword": "42"},
    {"level": "Middle school", "subject": "Science", "difficulty": "Beginner", "type": "Conceptual", "question": "What is photosynthesis in plants?", "expected_keyword": "sunlight"},
    {"level": "Secondary education", "subject": "Physics", "difficulty": "Intermediate", "type": "Formula", "question": "State Newton's second law of motion.", "expected_keyword": "force"},
    {"level": "Higher secondary", "subject": "Chemistry", "difficulty": "Intermediate", "type": "Conceptual", "question": "What is a covalent bond?", "expected_keyword": "electron"},
    {"level": "Competitive examinations", "subject": "Mathematics", "difficulty": "Advanced", "type": "Problem Solving", "question": "Find the derivative of x^3 + 2x.", "expected_keyword": "3x"},
    {"level": "Undergraduate education", "subject": "Computer Science", "difficulty": "Intermediate", "type": "Programming", "question": "What is the time complexity of binary search?", "expected_keyword": "log"},
    {"level": "Independent learning", "subject": "Business", "difficulty": "Beginner", "type": "Conceptual", "question": "What is the difference between revenue and profit?", "expected_keyword": "expense"},
]


def run_knowledge_evaluation(db: Session, run_llm: bool = False) -> EvaluationResult:
    """
    Run measurable evaluation across the multi-level EVALUATION_DATASET.
    Measures real retrieval hit rate, citation coverage, keyword relevance, and latency.
    Never fabricates scores.
    """
    from app.services.ai.ai_manager import execute_chat_with_fallback
    from app.services.ai.provider_registry import provider_registry

    active = provider_registry.get_active_provider()
    provider_label = f"{active.id}:{active.default_model()}" if active else "retrieval-only"

    latencies: List[float] = []
    retrieval_hits = 0
    citation_hits = 0
    relevance_hits = 0
    details: List[Dict[str, Any]] = []

    for item in EVALUATION_DATASET:
        t0 = time.perf_counter()
        retrieved = retrieve_approved_knowledge(db, item["question"], education_level=item["level"], top_k=3)
        has_retrieval = len(retrieved) > 0
        if has_retrieval:
            retrieval_hits += 1
            if all(r.get("source") and r.get("page_number") for r in retrieved):
                citation_hits += 1

        answered_ok = False
        if run_llm and active is not None:
            res = execute_chat_with_fallback(
                system_prompt=f"Answer concisely for a {item['level']} student.",
                history=[{"role": "user", "content": item["question"]}],
            )
            if not res["is_error"] and item["expected_keyword"].lower() in res["content"].lower():
                answered_ok = True
        elif has_retrieval and any(item["expected_keyword"].lower() in r["excerpt"].lower() for r in retrieved):
            answered_ok = True

        if answered_ok:
            relevance_hits += 1

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        latencies.append(elapsed_ms)
        details.append({
            "question": item["question"],
            "level": item["level"],
            "subject": item["subject"],
            "retrieved_count": len(retrieved),
            "answered_ok": answered_ok,
            "latency_ms": elapsed_ms,
        })

    n = len(EVALUATION_DATASET)
    record = EvaluationResult(
        dataset_size=n,
        retrieval_accuracy=round((retrieval_hits / n) * 100.0, 2),
        citation_accuracy=round((citation_hits / max(1, retrieval_hits)) * 100.0, 2) if retrieval_hits else 0.0,
        relevance_score=round((relevance_hits / n) * 100.0, 2),
        avg_latency_ms=round(sum(latencies) / max(1, len(latencies)), 2),
        provider_used=provider_label,
        details_json=json.dumps(details),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record
