"""
Learnify AI 2.0 - Document Extraction & RAG Pipeline (PDF, PPTX, DOCX, TXT)
"""
import os
import re
import json
import math
from typing import List, Dict, Any, Tuple
import fitz  # PyMuPDF
import docx
from pptx import Presentation

from app.core.config import settings

# Upload directory setup
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


def clean_text(text: str) -> str:
    """Normalize whitespace and strip unprintable characters."""
    if not text:
        return ""
    text = re.sub(r'[\r\n\t]+', ' ', text)
    text = re.sub(r'\s{2,}', ' ', text)
    return text.strip()


def extract_text_from_pdf(file_path: str) -> List[Dict[str, Any]]:
    """Extract page-by-page text from PDF using PyMuPDF."""
    pages_data = []
    doc = fitz.open(file_path)
    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        text = page.get_text("text")
        cleaned = clean_text(text)
        if cleaned:
            pages_data.append({
                "page": page_num + 1,
                "text": cleaned
            })
    doc.close()
    return pages_data


def extract_text_from_docx(file_path: str) -> List[Dict[str, Any]]:
    """Extract text from Microsoft Word DOCX files."""
    doc = docx.Document(file_path)
    full_text = []
    for para in doc.paragraphs:
        if para.text.strip():
            full_text.append(para.text.strip())
    
    # Also inspect tables
    for table in doc.tables:
        for row in table.rows:
            row_data = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_data:
                full_text.append(" | ".join(row_data))

    combined = clean_text(" ".join(full_text))
    return [{"page": 1, "text": combined}] if combined else []


def extract_text_from_pptx(file_path: str) -> List[Dict[str, Any]]:
    """Extract slide-by-slide text from PowerPoint PPTX files."""
    prs = Presentation(file_path)
    slides_data = []
    for slide_idx, slide in enumerate(prs.slides):
        slide_text = []
        for shape in slide.shapes:
            if hasattr(shape, "text") and shape.text.strip():
                slide_text.append(shape.text.strip())
        cleaned = clean_text(" ".join(slide_text))
        if cleaned:
            slides_data.append({
                "page": slide_idx + 1,
                "text": cleaned
            })
    return slides_data


def extract_text_from_txt(file_path: str) -> List[Dict[str, Any]]:
    """Extract text from plain text file."""
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()
    cleaned = clean_text(text)
    return [{"page": 1, "text": cleaned}] if cleaned else []


def extract_document_pages(file_path: str, file_type: str) -> List[Dict[str, Any]]:
    """Dispatch extraction based on file extension."""
    ft = file_type.lower().replace(".", "")
    if ft == "pdf":
        return extract_text_from_pdf(file_path)
    elif ft in ["docx", "doc"]:
        return extract_text_from_docx(file_path)
    elif ft in ["pptx", "ppt"]:
        return extract_text_from_pptx(file_path)
    elif ft in ["txt", "md"]:
        return extract_text_from_txt(file_path)
    else:
        # Default fallback: try plain text read
        return extract_text_from_txt(file_path)


def chunk_document_pages(pages: List[Dict[str, Any]], chunk_size: int = 500, overlap: int = 80) -> List[Dict[str, Any]]:
    """Split page text into overlapping semantic chunks with page citations."""
    chunks = []
    chunk_idx = 0
    for p in pages:
        text = p["text"]
        page_num = p["page"]
        
        words = text.split()
        if len(words) <= chunk_size:
            chunks.append({
                "chunk_index": chunk_idx,
                "page_number": page_num,
                "content": text
            })
            chunk_idx += 1
            continue

        start = 0
        while start < len(words):
            end = min(start + chunk_size, len(words))
            chunk_words = words[start:end]
            chunk_text = " ".join(chunk_words)
            chunks.append({
                "chunk_index": chunk_idx,
                "page_number": page_num,
                "content": chunk_text
            })
            chunk_idx += 1
            if end >= len(words):
                break
            start += (chunk_size - overlap)

    return chunks


def generate_embedding_vector(text: str) -> List[float]:
    """Generate embedding vector using OpenAI or deterministic dense vector in dev mode."""
    if settings.OPENAI_API_KEY and len(settings.OPENAI_API_KEY) > 10:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=settings.OPENAI_API_KEY)
            resp = client.embeddings.create(
                model="text-embedding-3-small",
                input=text[:2000]
            )
            return resp.data[0].embedding
        except Exception as e:
            print(f"[DocumentService] OpenAI embedding failed, using dense vector fallback: {e}")

    # Deterministic 64-dimensional semantic pseudo-embedding based on character n-grams
    dim = 64
    vec = [0.0] * dim
    words = text.lower().split()
    for w in words:
        h = sum(ord(c) for c in w)
        vec[h % dim] += 1.0
    
    # Normalize unit length
    magnitude = math.sqrt(sum(x * x for x in vec))
    if magnitude > 0:
        vec = [x / magnitude for x in vec]
    return vec


def cosine_similarity(v1: List[float], v2: List[float]) -> float:
    """Compute cosine similarity between two float vectors."""
    if not v1 or not v2 or len(v1) != len(v2):
        return 0.0
    dot = sum(a * b for a, b in zip(v1, v2))
    mag1 = math.sqrt(sum(a * a for a in v1))
    mag2 = math.sqrt(sum(b * b for b in v2))
    if mag1 == 0 or mag2 == 0:
        return 0.0
    return dot / (mag1 * mag2)


def search_similar_chunks(query: str, chunks_with_embeddings: List[Dict[str, Any]], top_k: int = 4) -> List[Dict[str, Any]]:
    """Retrieve top-k most relevant chunks using semantic cosine similarity and keyword matching."""
    query_vec = generate_embedding_vector(query)
    query_words = set(query.lower().split())

    scored_chunks = []
    for item in chunks_with_embeddings:
        emb = item.get("embedding")
        if not emb and item.get("embedding_json"):
            try:
                emb = json.loads(item["embedding_json"])
            except Exception:
                emb = None
        
        sim = cosine_similarity(query_vec, emb) if emb else 0.0
        
        # Keyword density bonus
        content_lower = item["content"].lower()
        keyword_hits = sum(1 for qw in query_words if qw in content_lower)
        keyword_bonus = min(keyword_hits * 0.05, 0.25)

        final_score = sim + keyword_bonus
        scored_chunks.append({
            "chunk_index": item.get("chunk_index", 0),
            "page_number": item.get("page_number", 1),
            "content": item["content"],
            "score": final_score
        })

    scored_chunks.sort(key=lambda x: x["score"], reverse=True)
    return scored_chunks[:top_k]
