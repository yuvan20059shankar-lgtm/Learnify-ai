"""
Learnify AI - Document Assistant (RAG) Comprehensive Tests
Covers PDF, DOCX, PPTX, TXT, empty/corrupted files, rename, retry, preview,
page-cited Q&A, summarization, multi-document comparison, save-as-note, and provider failure.
"""
import io
import uuid
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
import docx
import fitz
from pptx import Presentation
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings
from app.services.ai.ai_manager import _INVALID_CREDENTIAL_PROVIDERS

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_ai(monkeypatch):
    _INVALID_CREDENTIAL_PROVIDERS.clear()
    monkeypatch.setattr(settings, "DEFAULT_AI_PROVIDER", "")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-test-doc-key-1234567890")


@pytest.fixture
def hdrs():
    email = f"docs_{uuid.uuid4().hex[:8]}@learnify.ai"
    r = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "first_name": "Alex", "education_category": "High School"},
    )
    assert r.status_code == 201
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _mock_ai(text: str):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=text))],
        usage=SimpleNamespace(prompt_tokens=20, completion_tokens=30, total_tokens=50),
    )


def test_pdf_docx_pptx_upload_rename_preview_rag_compare_and_save_note(hdrs):
    # 1. Real 2-page PDF
    pdf = fitz.open()
    p1 = pdf.new_page()
    p1.insert_text((72, 72), "Page 1: Cellular respiration converts glucose into ATP energy.")
    p2 = pdf.new_page()
    p2.insert_text((72, 72), "Page 2: Mitochondria are the powerhouse of the cell.")
    pdf_bytes = pdf.tobytes()
    pdf.close()

    up_pdf = client.post("/api/v1/documents/upload", files={"file": ("bio.pdf", io.BytesIO(pdf_bytes), "application/pdf")}, headers=hdrs)
    assert up_pdf.status_code == 201
    pdf_id = up_pdf.json()["id"]
    assert up_pdf.json()["total_pages"] == 2

    # 2. Real DOCX
    d = docx.Document()
    d.add_paragraph("Photosynthesis uses sunlight and chlorophyll in plant chloroplasts.")
    docx_buf = io.BytesIO()
    d.save(docx_buf)
    up_docx = client.post(
        "/api/v1/documents/upload",
        files={"file": ("plants.docx", io.BytesIO(docx_buf.getvalue()), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        headers=hdrs,
    )
    assert up_docx.status_code == 201
    docx_id = up_docx.json()["id"]

    # 3. Real PPTX
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Newton's Laws"
    slide.placeholders[1].text = "Force equals mass times acceleration."
    pptx_buf = io.BytesIO()
    prs.save(pptx_buf)
    up_pptx = client.post(
        "/api/v1/documents/upload",
        files={"file": ("physics.pptx", io.BytesIO(pptx_buf.getvalue()), "application/vnd.openxmlformats-officedocument.presentationml.presentation")},
        headers=hdrs,
    )
    assert up_pptx.status_code == 201

    # 4. Rename & Preview
    ren = client.patch(f"/api/v1/documents/{pdf_id}", json={"filename": "Biology_Respiration.pdf"}, headers=hdrs)
    assert ren.status_code == 200
    assert ren.json()["filename"] == "Biology_Respiration.pdf"

    prev = client.get(f"/api/v1/documents/{pdf_id}/preview", headers=hdrs)
    assert prev.status_code == 200
    assert len(prev.json()["chunks"]) >= 2

    # 5. Grounded RAG Q&A (page 2), Summarization, Multi-Doc Compare, Save as Note
    with patch("openai.OpenAI") as mock_cls:
        mc = MagicMock()
        mc.chat.completions.create.return_value = _mock_ai("Mitochondria produce ATP (Page 2).")
        mock_cls.return_value = mc

        chat = client.post("/api/v1/documents/chat", json={"document_id": pdf_id, "query": "Explain page 2"}, headers=hdrs)
        assert chat.status_code == 200
        assert 2 in chat.json()["pages_cited"]
        assert chat.json()["is_grounded"] is True

        summ = client.post("/api/v1/documents/summarize", json={"document_id": pdf_id, "summary_type": "definitions"}, headers=hdrs)
        assert summ.status_code == 200

        cmp_resp = client.post("/api/v1/documents/compare", json={"document_ids": [pdf_id, docx_id]}, headers=hdrs)
        assert cmp_resp.status_code == 200
        assert len(cmp_resp.json()["compared_documents"]) == 2

    saved = client.post(
        f"/api/v1/documents/{pdf_id}/save-as-note",
        json={"title": "Respiration Notes", "content_markdown": "Mitochondria generate ATP."},
        headers=hdrs,
    )
    assert saved.status_code == 201


def test_empty_corrupted_scanned_and_provider_failure(hdrs, monkeypatch):
    # Empty file -> 400
    empty = client.post("/api/v1/documents/upload", files={"file": ("empty.txt", io.BytesIO(b""), "text/plain")}, headers=hdrs)
    assert empty.status_code == 400

    # Corrupted PDF -> status='failed' (and retry endpoint works cleanly)
    corrupt = client.post("/api/v1/documents/upload", files={"file": ("bad.pdf", io.BytesIO(b"not a valid pdf"), "application/pdf")}, headers=hdrs)
    assert corrupt.status_code == 201
    assert corrupt.json()["status"] == "failed"

    retry = client.post(f"/api/v1/documents/{corrupt.json()['id']}/retry", headers=hdrs)
    assert retry.status_code == 200
    assert retry.json()["status"] == "failed"

    # Scanned/blank PDF (no extractable text) -> status='failed'
    blank_pdf = fitz.open()
    blank_pdf.new_page()
    blank_bytes = blank_pdf.tobytes()
    blank_pdf.close()
    scanned = client.post("/api/v1/documents/upload", files={"file": ("scanned.pdf", io.BytesIO(blank_bytes), "application/pdf")}, headers=hdrs)
    assert scanned.status_code == 201
    assert scanned.json()["status"] == "failed"

    # AI provider failure on summarize -> 503
    txt_up = client.post("/api/v1/documents/upload", files={"file": ("ok.txt", io.BytesIO(b"Valid text content here."), "text/plain")}, headers=hdrs)
    doc_id = txt_up.json()["id"]
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "")
    with patch("app.services.ai.ollama_provider.OllamaProvider.detect_server_and_models") as mock_ol:
        mock_ol.return_value = {"cli_installed": False, "server_running": False, "models": [], "setup_instructions": "Install Ollama"}
        fail = client.post("/api/v1/documents/summarize", json={"document_id": doc_id}, headers=hdrs)
        assert fail.status_code == 503


def test_restful_document_detail_status_search_and_ownership(hdrs):
    pdf = fitz.open()
    p1 = pdf.new_page()
    p1.insert_text((72, 72), "Thermodynamics law one: energy is conserved.")
    up = client.post("/api/v1/documents/upload", files={"file": ("thermo.pdf", io.BytesIO(pdf.tobytes()), "application/pdf")}, headers=hdrs)
    pdf.close()
    assert up.status_code == 201
    doc_id = up.json()["id"]

    # Detail & status
    det = client.get(f"/api/v1/documents/{doc_id}", headers=hdrs)
    assert det.status_code == 200
    assert det.json()["filename"] == "thermo.pdf"

    st = client.get(f"/api/v1/documents/{doc_id}/status", headers=hdrs)
    assert st.status_code == 200
    assert st.json()["status"] == "indexed"
    assert st.json()["chunk_count"] >= 1

    # Search within document
    srch = client.get(f"/api/v1/documents/{doc_id}/search", params={"q": "conserved"}, headers=hdrs)
    assert srch.status_code == 200
    assert len(srch.json()["matches"]) >= 1
    assert srch.json()["matches"][0]["page_number"] == 1

    # RESTful /{id}/chat and /{id}/summarize
    with patch("openai.OpenAI") as mock_cls:
        mc = MagicMock()
        mc.chat.completions.create.return_value = _mock_ai("Energy is conserved (Page 1).")
        mock_cls.return_value = mc

        c_res = client.post(f"/api/v1/documents/{doc_id}/chat", json={"query": "What is law one?"}, headers=hdrs)
        assert c_res.status_code == 200
        assert 1 in c_res.json()["pages_cited"]

        s_res = client.post(f"/api/v1/documents/{doc_id}/summarize", json={"summary_type": "flashcards"}, headers=hdrs)
        assert s_res.status_code == 200
        assert s_res.json()["summary_type"] == "flashcards"

    # Cross-user ownership -> 404
    other_email = f"other_{uuid.uuid4().hex[:8]}@learnify.ai"
    reg2 = client.post(
        "/api/v1/auth/register",
        json={"email": other_email, "password": "Password123!", "first_name": "Sam", "education_category": "College"},
    )
    other_hdrs = {"Authorization": f"Bearer {reg2.json()['access_token']}"}
    assert client.get(f"/api/v1/documents/{doc_id}", headers=other_hdrs).status_code == 404
    assert client.post(f"/api/v1/documents/{doc_id}/chat", json={"query": "hi"}, headers=other_hdrs).status_code == 404
