"""
Learnify AI 2.0 - Phase 4 AI Tutor, RAG Documents, Notes, Questions, Flashcards & MindMaps Tests
"""
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


@pytest.fixture
def auth_headers():
    """Obtain valid demo student authorization headers."""
    resp = client.post("/api/v1/auth/demo", params={"role": "student"})
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def second_user_headers():
    """Register and obtain headers for a second student to test cross-tenant isolation."""
    email = "student2_phase4@learnify.ai"
    client.post("/api/v1/auth/register", json={
        "email": email,
        "password": "Password123!",
        "full_name": "Student Two",
        "role": "student"
    })
    resp = client.post("/api/v1/auth/login", json={
        "email": email,
        "password": "Password123!"
    })
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_ai_tutor_chat_and_conversations(auth_headers):
    """Test AI Tutor conversational chat, mode switching, and history retrieval."""
    # 1. Start chat in Learn Mode
    chat_resp = client.post("/api/v1/ai/chat", json={
        "message": "Explain Binary Search and its time complexity",
        "mode": "Learn Mode"
    }, headers=auth_headers)
    assert chat_resp.status_code == 200
    data = chat_resp.json()
    assert "content" in data
    assert len(data["content"]) > 30
    assert data["mode"] == "Learn Mode"
    assert "follow_up_suggestions" in data
    conv_id = data["conversation_id"]

    # 2. Continue conversation in Exam Mode
    chat_resp2 = client.post("/api/v1/ai/chat", json={
        "conversation_id": conv_id,
        "message": "What is the worst-case proof for this?",
        "mode": "Exam Mode"
    }, headers=auth_headers)
    assert chat_resp2.status_code == 200
    assert chat_resp2.json()["conversation_id"] == conv_id

    # 3. Retrieve conversation history
    detail_resp = client.get(f"/api/v1/ai/conversations/{conv_id}", headers=auth_headers)
    assert detail_resp.status_code == 200
    detail_data = detail_resp.json()
    assert len(detail_data["messages"]) >= 2

    # 4. List user conversations
    list_resp = client.get("/api/v1/ai/conversations", headers=auth_headers)
    assert list_resp.status_code == 200
    assert any(c["id"] == conv_id for c in list_resp.json())


def test_interactive_teach_me_workflow(auth_headers):
    """Test Teach Me Mode evaluation and pedagogical step progression."""
    resp = client.post("/api/v1/ai/teach-me", json={
        "subject": "Algorithms",
        "topic": "Divide and Conquer",
        "current_step": 0
    }, headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["current_step"] == 0
    assert data["next_step"] == 1
    assert "stage_name" in data
    assert data["can_advance"] is True


def test_document_assistant_and_rag(auth_headers):
    """Test listing seeded documents and querying with grounded RAG citations."""
    # 1. Get documents list (auto-seeds initial document)
    doc_resp = client.get("/api/v1/documents", headers=auth_headers)
    assert doc_resp.status_code == 200
    docs = doc_resp.json()
    assert len(docs) >= 1
    doc_id = docs[0]["id"]

    # 2. Chat with PDF document
    chat_resp = client.post("/api/v1/documents/chat", json={
        "document_id": doc_id,
        "query": "What is Dijkstra's algorithm complexity according to the document?"
    }, headers=auth_headers)
    assert chat_resp.status_code == 200
    rag_data = chat_resp.json()
    assert "answer" in rag_data
    assert "pages_cited" in rag_data
    assert rag_data["document_id"] == doc_id


def test_notes_generator_lifecycle(auth_headers):
    """Test AI Notes generation, update, pinning, and retrieval."""
    # 1. Generate note
    gen_resp = client.post("/api/v1/notes/generate", json={
        "subject": "Database Management Systems",
        "topic": "B-Tree Indexing and Concurrency",
        "style": "Exam-oriented notes",
        "difficulty": "Hard"
    }, headers=auth_headers)
    assert gen_resp.status_code == 201
    note = gen_resp.json()
    assert "B-Tree" in note["title"]
    assert note["style"] == "Exam-oriented notes"
    note_id = note["id"]

    # 2. Update note (pinning)
    update_resp = client.put(f"/api/v1/notes/{note_id}", json={
        "is_pinned": True,
        "title": "B-Tree Indexing and Concurrency [Pinned Revision]"
    }, headers=auth_headers)
    assert update_resp.status_code == 200
    assert update_resp.json()["is_pinned"] is True

    # 3. Retrieve notes list
    notes_list = client.get("/api/v1/notes", headers=auth_headers)
    assert notes_list.status_code == 200
    assert any(n["id"] == note_id for n in notes_list.json())


def test_questions_generator(auth_headers):
    """Test generating examination questions with MCQs and explanations."""
    resp = client.post("/api/v1/questions/generate", json={
        "subject": "Operating Systems",
        "topic": "Process Synchronization & Semaphores",
        "question_type": "MCQ",
        "difficulty": "Medium",
        "count": 3
    }, headers=auth_headers)
    assert resp.status_code == 201
    questions = resp.json()
    assert len(questions) >= 1
    for q in questions:
        assert "question_text" in q
        assert "correct_answer" in q
        assert "explanation" in q


def test_flashcards_and_spaced_repetition(auth_headers):
    """Test flashcard generation and Leitner spaced repetition review rating."""
    # 1. Generate flashcards
    gen_resp = client.post("/api/v1/flashcards/generate", json={
        "subject": "Computer Networks",
        "topic": "TCP Three-Way Handshake",
        "count": 3
    }, headers=auth_headers)
    assert gen_resp.status_code == 201
    cards = gen_resp.json()
    assert len(cards) >= 1
    card_id = cards[0]["id"]
    assert cards[0]["box"] == 1

    # 2. Review flashcard with rating 4 (Easy)
    review_resp = client.patch(f"/api/v1/flashcards/{card_id}/review", json={
        "rating": 4
    }, headers=auth_headers)
    assert review_resp.status_code == 200
    reviewed_card = review_resp.json()
    assert reviewed_card["box"] == 2
    assert reviewed_card["repetitions"] == 1


def test_mindmap_generation(auth_headers):
    """Test mind map hierarchical tree generation."""
    resp = client.post("/api/v1/mindmaps/generate", json={
        "subject": "Software Engineering",
        "topic": "Microservices vs Monolithic Architecture"
    }, headers=auth_headers)
    assert resp.status_code == 201
    data = resp.json()
    assert "nodes" in data
    assert "children" in data["nodes"]
    assert len(data["nodes"]["children"]) >= 3


def test_tenant_isolation(auth_headers, second_user_headers):
    """Verify that a student cannot access another student's conversations, documents, or notes."""
    # Create conversation for student 1
    conv_resp = client.post("/api/v1/ai/chat", json={
        "message": "Private Student 1 Research Query",
        "mode": "Learn Mode"
    }, headers=auth_headers)
    conv_id = conv_resp.json()["conversation_id"]

    # Student 2 attempts to fetch Student 1's conversation
    forbidden_resp = client.get(f"/api/v1/ai/conversations/{conv_id}", headers=second_user_headers)
    assert forbidden_resp.status_code == 404

    # Student 2 attempts to delete Student 1's conversation
    del_resp = client.delete(f"/api/v1/ai/conversations/{conv_id}", headers=second_user_headers)
    assert del_resp.status_code == 404
