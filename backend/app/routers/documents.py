"""
Learnify AI 2.0 - AI Document Assistant (PDF, PPTX, DOCX, TXT)
Supports Upload, Validation, Preview, Rename, Retry, Grounded RAG Q&A, Summarization, Multi-Doc Compare, and Notes Integration.
"""
import json
import os
import re
import shutil
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.ai_learning import Document, DocumentChunk, GeneratedNote
from app.models.user import User
from app.routers.auth import get_current_user
from app.schemas.ai_learning import DocumentChatRequest, DocumentChatResponse, DocumentOut
from app.services.ai.ai_manager import execute_chat_with_fallback
from app.services.document_service import (
    UPLOAD_DIR,
    chunk_document_pages,
    extract_document_pages,
    generate_embedding_vector,
    search_similar_chunks,
)

router = APIRouter(prefix="/documents", tags=["Chat with PDF & Document Assistant (RAG)"])

MAX_DOC_BYTES = 25 * 1024 * 1024
ALLOWED_DOC_EXTS = {".pdf", ".pptx", ".ppt", ".docx", ".doc", ".txt", ".md"}


class DocumentRenameRequest(BaseModel):
    filename: str


class DocumentSummarizeRequest(BaseModel):
    document_id: str
    summary_type: str = "complete"  # complete, chapter, section, revision, definitions, concepts, formulas, last_minute, key_points, questions, flashcards


class DocumentPathChatRequest(BaseModel):
    query: str


class DocumentPathSummarizeRequest(BaseModel):
    summary_type: str = "complete"


class DocumentCompareRequest(BaseModel):
    document_ids: List[str]
    query: str = "Compare topics, similarities, differences, and missing concepts across these documents."


class SaveDocumentNoteRequest(BaseModel):
    title: str
    content_markdown: str


def _edu_level(user: User) -> str:
    return getattr(user.profile, "education_category", "High School") if user.profile else "High School"


def _index_document_file(db: Session, doc: Document, ext: str) -> None:
    """Extract text, chunk, and embed a Document; marks status='failed' if unreadable or scanned."""
    try:
        extracted_pages = extract_document_pages(doc.file_path, ext)
    except Exception as exc:
        doc.status = "failed"
        doc.summary = f"Processing failed: {str(exc)[:200]}"
        db.commit()
        db.refresh(doc)
        return

    if not extracted_pages:
        doc.status = "failed"
        doc.total_pages = 0
        doc.summary = "No extractable text found (empty or scanned image-only document)."
        db.commit()
        db.refresh(doc)
        return

    chunks = chunk_document_pages(extracted_pages, chunk_size=300, overlap=50)
    db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).delete()
    for c in chunks:
        emb = generate_embedding_vector(c["content"])
        db.add(DocumentChunk(
            document_id=doc.id,
            chunk_index=c["chunk_index"],
            page_number=c["page_number"],
            content=c["content"],
            embedding_json=json.dumps(emb),
        ))

    doc.total_pages = len(extracted_pages)
    doc.status = "indexed"
    doc.summary = f"Extracted {len(chunks)} searchable sections across {len(extracted_pages)} page(s)."
    db.commit()
    db.refresh(doc)


@router.get("", response_model=List[DocumentOut])
def get_user_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve all uploaded documents belonging to current user."""
    docs = (
        db.query(Document)
        .filter(Document.user_id == current_user.id)
        .order_by(Document.created_at.desc())
        .all()
    )
    if not docs:
        sample_doc = Document(
            user_id=current_user.id,
            filename="Getting_Started_Study_Guide.txt",
            file_type="txt",
            file_size=1024,
            file_path="uploads/Getting_Started_Study_Guide.txt",
            total_pages=1,
            status="indexed",
            summary="Sample study guide. Upload your own PDF, DOCX, PPTX, or TXT files above.",
        )
        db.add(sample_doc)
        db.flush()
        txt = "Active recall and spaced repetition improve long-term memory retention across all subjects."
        db.add(DocumentChunk(
            document_id=sample_doc.id,
            chunk_index=0,
            page_number=1,
            content=txt,
            embedding_json=json.dumps(generate_embedding_vector(txt)),
        ))
        db.commit()
        db.refresh(sample_doc)
        docs = [sample_doc]
    return docs


@router.post("/upload", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    subject_id: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload PDF, PPTX, DOCX, or TXT file, validate size/format, and index chunks."""
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_DOC_EXTS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '{ext}'. Supported: {', '.join(sorted(ALLOWED_DOC_EXTS))}",
        )

    raw_bytes = await file.read()
    if len(raw_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(raw_bytes) > MAX_DOC_BYTES:
        raise HTTPException(status_code=400, detail="File exceeds 25 MB limit.")

    user_upload_dir = os.path.join(UPLOAD_DIR, current_user.id)
    os.makedirs(user_upload_dir, exist_ok=True)
    safe_name = os.path.basename(file.filename or f"document{ext}")
    file_path = os.path.join(user_upload_dir, f"{int(datetime.now().timestamp())}_{safe_name}")
    with open(file_path, "wb") as buf:
        buf.write(raw_bytes)

    doc_record = Document(
        user_id=current_user.id,
        subject_id=subject_id if subject_id else None,
        filename=safe_name,
        file_type=ext.lstrip("."),
        file_size=len(raw_bytes),
        file_path=file_path,
        total_pages=1,
        status="processing",
        summary="Processing document...",
    )
    db.add(doc_record)
    db.flush()
    _index_document_file(db, doc_record, ext)
    return doc_record


@router.patch("/{document_id}", response_model=DocumentOut)
def rename_document(
    document_id: str,
    data: DocumentRenameRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == document_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if not data.filename.strip():
        raise HTTPException(status_code=400, detail="Filename cannot be empty.")
    doc.filename = data.filename.strip()
    db.commit()
    db.refresh(doc)
    return doc


@router.post("/{document_id}/retry", response_model=DocumentOut)
def retry_document_processing(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == document_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if not os.path.exists(doc.file_path):
        raise HTTPException(status_code=404, detail="Original file missing on disk.")
    ext = f".{doc.file_type.lstrip('.')}"
    _index_document_file(db, doc, ext)
    return doc


@router.get("/{document_id}/preview")
def get_document_preview(
    document_id: str,
    page: Optional[int] = None,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == document_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    q = db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id)
    if page is not None:
        q = q.filter(DocumentChunk.page_number == page)
    chunks = q.order_by(DocumentChunk.chunk_index.asc()).limit(max(1, min(limit, 300))).all()
    return {
        "document_id": doc.id,
        "filename": doc.filename,
        "status": doc.status,
        "total_pages": doc.total_pages,
        "chunks": [
            {"chunk_index": c.chunk_index, "page_number": c.page_number, "content": c.content}
            for c in chunks
        ],
    }


@router.get("/{document_id}/status")
def get_document_status(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == document_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    chunk_count = db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).count()
    return {
        "document_id": doc.id,
        "filename": doc.filename,
        "status": doc.status,
        "total_pages": doc.total_pages,
        "chunk_count": chunk_count,
        "summary": doc.summary,
    }


@router.get("/{document_id}/search")
def search_within_document(
    document_id: str,
    q: str = "",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == document_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    term = q.strip()
    if not term:
        return {"document_id": doc.id, "query": "", "matches": []}
    chunks = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == doc.id)
        .order_by(DocumentChunk.chunk_index.asc())
        .all()
    )
    needle = term.lower()
    matches = [
        {"chunk_index": c.chunk_index, "page_number": c.page_number, "content": c.content}
        for c in chunks
        if needle in c.content.lower()
    ][:40]
    return {"document_id": doc.id, "query": term, "matches": matches}


def _run_document_chat(doc: Document, query: str, current_user: User, db: Session) -> DocumentChatResponse:
    chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).all()
    if not chunks:
        raise HTTPException(status_code=400, detail="Document has no searchable text indexed.")

    chunk_dicts = [
        {"chunk_index": c.chunk_index, "page_number": c.page_number, "content": c.content, "embedding_json": c.embedding_json}
        for c in chunks
    ]

    page_match = re.search(r"\bpage\s+(\d+)\b", query.lower())
    top_matches = []
    if page_match:
        target_page = int(page_match.group(1))
        top_matches = [c for c in chunk_dicts if c["page_number"] == target_page][:4]

    if not top_matches:
        top_matches = search_similar_chunks(query, chunk_dicts, top_k=4)

    pages_cited = sorted({c["page_number"] for c in top_matches})
    context_text = "\n\n".join(f"[Page {c['page_number']}]: {c['content']}" for c in top_matches)

    edu_lvl = _edu_level(current_user)
    system_prompt = (
        f"You are Learnify AI Document Assistant helping a {edu_lvl} student understand '{doc.filename}'.\n"
        "Rules:\n"
        "- Base your answer on the Retrieved Document Passages below.\n"
        "- Cite ONLY the exact page numbers present in those passages (e.g. 'Page X'). Never invent page numbers.\n"
        "- Clearly distinguish information found in the document from any general background explanation.\n"
        "- If the passages do not contain the requested answer, state clearly that the document does not contain that information."
    )
    res = execute_chat_with_fallback(
        system_prompt=system_prompt,
        history=[{"role": "user", "content": f"Retrieved Document Passages:\n{context_text}\n\nStudent Question: {query}"}],
    )
    if res.get("is_error"):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=res.get("content", "AI provider unavailable."))

    return DocumentChatResponse(
        document_id=doc.id,
        query=query,
        answer=res["content"],
        pages_cited=pages_cited,
        is_grounded=len(top_matches) > 0,
        is_dev_mode=False,
    )


@router.post("/chat", response_model=DocumentChatResponse)
def document_chat(
    data: DocumentChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Query an uploaded document with grounded RAG retrieval and verified page/slide citations."""
    doc = db.query(Document).filter(Document.id == data.document_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found or access denied.")
    return _run_document_chat(doc, data.query, current_user, db)


@router.post("/{document_id}/chat", response_model=DocumentChatResponse)
def document_chat_by_id(
    document_id: str,
    data: DocumentPathChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """RESTful alias for querying a specific document by ID with grounded RAG retrieval."""
    doc = db.query(Document).filter(Document.id == document_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found or access denied.")
    return _run_document_chat(doc, data.query, current_user, db)


def _run_document_summarize(doc: Document, summary_type: str, current_user: User, db: Session) -> dict:
    chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).order_by(DocumentChunk.chunk_index.asc()).limit(16).all()
    if not chunks:
        raise HTTPException(status_code=400, detail="Document has no indexed text to summarize.")

    excerpt = "\n".join(f"[Page {c.page_number}]: {c.content}" for c in chunks)
    edu_lvl = _edu_level(current_user)
    summary_prompts = {
        "complete": "Create a complete, well-structured summary of this document.",
        "chapter": "Provide chapter-by-chapter or major topic summaries.",
        "section": "Provide section-wise summaries preserving order.",
        "revision": "Create short revision notes from this document.",
        "definitions": "Extract all important definitions and key terms.",
        "concepts": "Explain the core concepts clearly.",
        "formulas": "Extract and explain all key formulas or rules.",
        "last_minute": "Create an ultra-concise last-minute revision sheet.",
        "key_points": "Extract the most important key points and takeaways as clear bullet points.",
        "questions": "Generate practice questions with brief answer keys grounded in this document.",
        "flashcards": "Create Q&A study flashcards grounded in the key facts and definitions of this document.",
    }
    task = summary_prompts.get(summary_type, summary_prompts["complete"])
    res = execute_chat_with_fallback(
        system_prompt=f"You are Learnify AI summarizing '{doc.filename}' for a {edu_lvl} student. Cite only verified page numbers shown.",
        history=[{"role": "user", "content": f"{task}\n\nDocument Excerpts:\n{excerpt[:12000]}"}],
    )
    if res.get("is_error"):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=res.get("content", "AI provider unavailable."))
    return {"document_id": doc.id, "summary_type": summary_type, "summary": res["content"]}


@router.post("/summarize")
def summarize_document(
    data: DocumentSummarizeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == data.document_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    return _run_document_summarize(doc, data.summary_type, current_user, db)


@router.post("/{document_id}/summarize")
def summarize_document_by_id(
    document_id: str,
    data: DocumentPathSummarizeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == document_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    return _run_document_summarize(doc, data.summary_type, current_user, db)


@router.post("/compare")
def compare_documents(
    data: DocumentCompareRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Compare 2+ user-owned documents (topics, similarities, differences, missing concepts)."""
    if len(data.document_ids) < 2:
        raise HTTPException(status_code=400, detail="Select at least 2 documents to compare.")

    docs = db.query(Document).filter(
        Document.id.in_(data.document_ids),
        Document.user_id == current_user.id,
    ).all()
    if len(docs) < 2:
        raise HTTPException(status_code=404, detail="One or more selected documents were not found or access denied.")

    blocks = []
    for d in docs:
        chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == d.id).order_by(DocumentChunk.chunk_index.asc()).limit(6).all()
        text = "\n".join(f"(Page {c.page_number}) {c.content}" for c in chunks)
        blocks.append(f"=== DOCUMENT: {d.filename} ===\n{text[:3500]}")

    edu_lvl = _edu_level(current_user)
    res = execute_chat_with_fallback(
        system_prompt=f"You are Learnify AI comparing multiple study documents for a {edu_lvl} student. Cite exact document filenames and verified page numbers.",
        history=[{"role": "user", "content": f"Task: {data.query}\n\n" + "\n\n".join(blocks)}],
    )
    if res.get("is_error"):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=res.get("content", "AI provider unavailable."))

    return {"compared_documents": [d.filename for d in docs], "comparison": res["content"]}


@router.post("/{document_id}/save-as-note", status_code=status.HTTP_201_CREATED)
def save_document_explanation_as_note(
    document_id: str,
    data: SaveDocumentNoteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == document_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    note = GeneratedNote(
        user_id=current_user.id,
        subject_id=doc.subject_id,
        title=data.title.strip() or f"Notes from {doc.filename}",
        style="Concept explanations",
        topic=doc.filename,
        difficulty="Medium",
        content_markdown=data.content_markdown,
        tags=f"document,{doc.file_type}",
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return {"status": "saved", "note_id": note.id, "title": note.title}


@router.get("/{document_id}", response_model=DocumentOut)
def get_document_by_id(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == document_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    return doc


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == document_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found or access denied.")
    if doc.file_path and os.path.exists(doc.file_path):
        try:
            os.remove(doc.file_path)
        except Exception:
            pass
    db.delete(doc)
    db.commit()
    return None
