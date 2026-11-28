"""
Learnify AI - Educational Knowledge Base, RAG Retrieval, Feedback & Measurable Evaluation Tests
"""
import io
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


@pytest.fixture
def student_headers():
    resp = client.post("/api/v1/auth/demo", params={"role": "student"})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture
def admin_headers():
    resp = client.post("/api/v1/auth/demo", params={"role": "admin"})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_health_and_readiness_endpoints():
    h = client.get("/api/v1/health")
    assert h.status_code == 200
    assert h.json()["status"] == "healthy"

    r = client.get("/api/v1/ready")
    assert r.status_code == 200
    assert r.json()["ready"] is True
    assert r.json()["database"] == "connected"


def test_knowledge_categories_and_rbac(student_headers):
    cats = client.get("/api/v1/knowledge/categories")
    assert cats.status_code == 200
    assert len(cats.json()["categories"]) == 10

    # Student cannot upload or view admin dashboard
    up = client.post(
        "/api/v1/knowledge/documents/upload",
        data={"title": "Test", "education_level": "Secondary education", "subject": "Physics"},
        files={"file": ("notes.txt", io.BytesIO(b"Newton second law F=ma"), "text/plain")},
        headers=student_headers,
    )
    assert up.status_code == 403
    dash = client.get("/api/v1/knowledge/dashboard", headers=student_headers)
    assert dash.status_code == 403


def test_knowledge_upload_approval_gate_rag_and_evaluation(admin_headers, student_headers):
    content = (
        b"Photosynthesis is the process by which green plants use sunlight, water, and carbon dioxide "
        b"to produce glucose and oxygen. Newton's second law states that force equals mass times acceleration (F = ma). "
        b"Binary search has O(log n) time complexity on sorted arrays."
    )
    up = client.post(
        "/api/v1/knowledge/documents/upload",
        data={
            "title": "Universal Science & CS Reference",
            "education_level": "Middle school",
            "subject": "Science",
            "source": "Open Educational Textbook",
        },
        files={"file": ("science_ref.txt", io.BytesIO(content), "text/plain")},
        headers=admin_headers,
    )
    assert up.status_code == 201
    doc = up.json()
    doc_id = doc["id"]
    assert doc["is_approved"] is False

    # Unapproved documents must NEVER be retrieved
    s_unapproved = client.get(
        "/api/v1/knowledge/search",
        params={"query": "photosynthesis sunlight plants"},
        headers=student_headers,
    )
    assert s_unapproved.status_code == 200
    assert all(r["document_id"] != doc_id for r in s_unapproved.json()["results"])

    # Admin approves document
    app_resp = client.post(
        f"/api/v1/knowledge/documents/{doc_id}/approve",
        json={"is_approved": True},
        headers=admin_headers,
    )
    assert app_resp.status_code == 200
    assert app_resp.json()["is_approved"] is True

    # Now approved document IS retrieved with source & page citation
    s_approved = client.get(
        "/api/v1/knowledge/search",
        params={"query": "photosynthesis sunlight plants"},
        headers=student_headers,
    )
    assert s_approved.status_code == 200
    hits = [r for r in s_approved.json()["results"] if r["document_id"] == doc_id]
    assert len(hits) >= 1
    assert hits[0]["source"] == "Open Educational Textbook"
    assert hits[0]["page_number"] >= 1

    # Run measurable evaluation
    ev = client.post("/api/v1/knowledge/evaluate", json={"run_llm": False}, headers=admin_headers)
    assert ev.status_code == 200
    ev_body = ev.json()
    assert ev_body["dataset_size"] == 7
    assert ev_body["retrieval_accuracy"] > 0.0
    assert ev_body["citation_accuracy"] == 100.0

    # Cleanup
    del_resp = client.delete(f"/api/v1/knowledge/documents/{doc_id}", headers=admin_headers)
    assert del_resp.status_code == 204

def test_pdf_ingestion_large_doc_duplicates_and_metadata_update(admin_headers, student_headers):
    """Test real PDF ingestion, large multi-page chunking, duplicate prevention, and metadata PATCH."""
    import fitz

    # Create a real 3-page PDF in memory (> 5,000 chars)
    doc_pdf = fitz.open()
    for p_idx in range(1, 4):
        page = doc_pdf.new_page()
        body = (
            f"Page {p_idx}: Thermodynamics and Entropy. "
            "The first law of thermodynamics states conservation of energy. "
            "The second law states entropy of an isolated system never decreases. "
        ) * 18
        page.insert_text((72, 72), body)
    pdf_bytes = doc_pdf.tobytes()
    doc_pdf.close()

    up = client.post(
        "/api/v1/knowledge/documents/upload",
        data={
            "title": "Thermodynamics Textbook",
            "education_level": "Higher secondary",
            "subject": "Physics",
            "chapter": "Chapter 12",
            "difficulty_level": "Intermediate",
            "source": "OpenStax Physics",
        },
        files={"file": ("thermo.pdf", io.BytesIO(pdf_bytes), "application/pdf")},
        headers=admin_headers,
    )
    assert up.status_code == 201
    doc_id = up.json()["id"]

    # Duplicate upload must be rejected (409)
    dup = client.post(
        "/api/v1/knowledge/documents/upload",
        data={"title": "Thermodynamics Duplicate", "education_level": "Higher secondary", "subject": "Physics"},
        files={"file": ("thermo_copy.pdf", io.BytesIO(pdf_bytes), "application/pdf")},
        headers=admin_headers,
    )
    assert dup.status_code == 409

    # Update metadata via PATCH
    patch = client.patch(
        f"/api/v1/knowledge/documents/{doc_id}",
        json={"chapter": "Chapter 14: Thermodynamics", "difficulty_level": "Advanced"},
        headers=admin_headers,
    )
    assert patch.status_code == 200
    assert patch.json()["chapter"] == "Chapter 14: Thermodynamics"
    assert patch.json()["difficulty_level"] == "Advanced"
    assert patch.json()["chunk_count"] >= 3

    # Approve and query matching vs non-matching questions
    client.post(f"/api/v1/knowledge/documents/{doc_id}/approve", json={"is_approved": True}, headers=admin_headers)

    hit = client.get(
        "/api/v1/knowledge/search",
        params={"query": "entropy isolated system thermodynamics", "subject": "Physics"},
        headers=student_headers,
    )
    assert hit.status_code == 200
    assert any(r["document_id"] == doc_id for r in hit.json()["results"])

    no_hit = client.get(
        "/api/v1/knowledge/search",
        params={"query": "medieval european feudalism", "subject": "History"},
        headers=student_headers,
    )
    assert no_hit.status_code == 200
    assert no_hit.json()["count"] == 0

    client.delete(f"/api/v1/knowledge/documents/{doc_id}", headers=admin_headers)
