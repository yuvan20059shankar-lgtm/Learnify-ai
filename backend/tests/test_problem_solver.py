"""
Learnify AI - AI Problem Solver & Verification Tests
Covers safe AST math evaluator, chemical equation balance checker, multi-subject solving,
image-based solving, empty/ambiguous inputs, save-as-note, and AI provider failure handling.
"""
import io
import uuid
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings
from app.services.ai.ai_manager import _INVALID_CREDENTIAL_PROVIDERS
from app.services.problem_solver_service import safe_eval_math_expr, verify_chemical_equation

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_ai(monkeypatch):
    _INVALID_CREDENTIAL_PROVIDERS.clear()
    monkeypatch.setattr(settings, "DEFAULT_AI_PROVIDER", "")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-test-solver-key-1234567890")


@pytest.fixture
def hdrs():
    email = f"solver_{uuid.uuid4().hex[:8]}@learnify.ai"
    r = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "first_name": "Mia", "education_category": "High School"},
    )
    assert r.status_code == 201
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _mock_ai(text: str):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=text))],
        usage=SimpleNamespace(prompt_tokens=20, completion_tokens=30, total_tokens=50),
    )


def test_safe_math_and_chemistry_verifiers():
    assert safe_eval_math_expr("25 * 48") == 1200.0
    assert safe_eval_math_expr("sqrt(144) + 2^3") == 20.0
    assert safe_eval_math_expr("__import__('os').system('echo hi')") is None

    bal = verify_chemical_equation("2H2 + O2 -> 2H2O")
    assert bal is not None and bal["balanced"] is True
    unbal = verify_chemical_equation("H2 + O2 -> H2O")
    assert unbal is not None and unbal["balanced"] is False


def test_solve_math_chemistry_programming_image_and_save_note(hdrs):
    with patch("openai.OpenAI") as mock_cls:
        mc = MagicMock()
        mc.chat.completions.create.return_value = _mock_ai("1. **Problem Understanding**\n25 * 48 = 1200.")
        mock_cls.return_value = mc

        # 1. Math problem with AST verification
        m = client.post(
            "/api/v1/ai/solve",
            json={"problem": "Calculate 25 * 48", "subject": "Mathematics"},
            headers=hdrs,
        )
        assert m.status_code == 200
        assert m.json()["verification"]["verified"] is True
        assert m.json()["verification"]["computed_value"] == 1200.0

        # 2. Chemistry equation verification
        c = client.post(
            "/api/v1/ai/solve",
            json={"problem": "Check if 2H2 + O2 -> 2H2O is balanced", "subject": "Chemistry"},
            headers=hdrs,
        )
        assert c.status_code == 200
        assert c.json()["verification"]["balanced"] is True

        # 3. Programming debugging
        p = client.post(
            "/api/v1/ai/solve",
            json={"problem": "Fix the off-by-one error", "subject": "Programming", "code_snippet": "for i in range(len(arr)+1): print(arr[i])"},
            headers=hdrs,
        )
        assert p.status_code == 200

        # 4. Image-based question
        png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
        up_img = client.post("/api/v1/ai/attachments/upload", files={"file": ("q.png", io.BytesIO(png_bytes), "image/png")}, headers=hdrs)
        img_res = client.post(
            "/api/v1/ai/solve",
            json={"problem": "Solve the problem in this image", "subject": "Physics", "attachment_ids": [up_img.json()["id"]]},
            headers=hdrs,
        )
        assert img_res.status_code == 200

    # 5. Save solution as note
    sn = client.post(
        "/api/v1/ai/solve/save-note",
        json={"title": "Solved: 25 * 48", "subject": "Mathematics", "content_markdown": m.json()["solution"]},
        headers=hdrs,
    )
    assert sn.status_code == 201


def test_empty_problem_and_provider_failure(hdrs, monkeypatch):
    empty = client.post("/api/v1/ai/solve", json={"problem": "   ", "subject": "Biology"}, headers=hdrs)
    assert empty.status_code == 422

    monkeypatch.setattr(settings, "OPENAI_API_KEY", "")
    with patch("app.services.ai.ollama_provider.OllamaProvider.detect_server_and_models") as mock_ol:
        mock_ol.return_value = {"cli_installed": False, "server_running": False, "models": [], "setup_instructions": "Install Ollama"}
        fail = client.post("/api/v1/ai/solve", json={"problem": "Explain photosynthesis", "subject": "Biology"}, headers=hdrs)
        assert fail.status_code == 503


def test_problems_workspace_upload_solve_followup_save_and_history(hdrs):
    import fitz

    # 1. Upload a PDF problem with extractable text
    pdf = fitz.open()
    p1 = pdf.new_page()
    p1.insert_text((72, 72), "Calculate the kinetic energy of a 2 kg mass moving at 3 m/s.")
    pdf_bytes = pdf.tobytes()
    pdf.close()

    up = client.post(
        "/api/v1/problems/upload",
        files={"file": ("physics_q.pdf", io.BytesIO(pdf_bytes), "application/pdf")},
        headers=hdrs,
    )
    assert up.status_code == 201
    assert "kinetic energy" in (up.json()["extracted_text"] or "").lower()
    att_id = up.json()["id"]

    # 2. Solve Physics + Biology + CS problems via /api/v1/problems/solve
    with patch("openai.OpenAI") as mock_cls:
        mc = MagicMock()
        mc.chat.completions.create.return_value = _mock_ai(
            "1. **Problem Understanding**\nCompute $KE = \\frac{1}{2}mv^2 = 9\\text{ J}$."
        )
        mock_cls.return_value = mc

        phys = client.post(
            "/api/v1/problems/solve",
            json={
                "problem": "Find kinetic energy for m=2 kg, v=3 m/s",
                "subject": "Physics",
                "topic": "Mechanics",
                "input_type": "pdf",
                "attachment_ids": [att_id],
            },
            headers=hdrs,
        )
        assert phys.status_code == 200
        prob_id = phys.json()["id"]
        assert "\\frac{1}{2}" in phys.json()["solution"]

        # 3. Follow-up (simpler + custom)
        fu1 = client.post(
            "/api/v1/problems/follow-up",
            json={"problem_id": prob_id, "action": "simpler"},
            headers=hdrs,
        )
        assert fu1.status_code == 200
        assert len(fu1.json()["follow_ups"]) == 2

        fu2 = client.post(
            "/api/v1/problems/follow-up",
            json={"problem_id": prob_id, "action": "custom", "question": "Why is velocity squared?"},
            headers=hdrs,
        )
        assert fu2.status_code == 200
        assert len(fu2.json()["follow_ups"]) == 4

    # 4. Save solution & list history/saved
    sv = client.post(
        "/api/v1/problems/save",
        json={"problem_id": prob_id, "is_saved": True, "save_as_note": True},
        headers=hdrs,
    )
    assert sv.status_code == 200
    assert sv.json()["is_saved"] is True
    assert sv.json()["note_id"] is not None

    hist = client.get("/api/v1/problems/history", params={"q": "kinetic", "subject": "Physics"}, headers=hdrs)
    assert hist.status_code == 200
    assert any(h["id"] == prob_id for h in hist.json())

    saved = client.get("/api/v1/problems/saved", headers=hdrs)
    assert saved.status_code == 200
    assert any(s["id"] == prob_id for s in saved.json())

    # 5. Cross-user ownership -> 404
    other_email = f"otherp_{uuid.uuid4().hex[:8]}@learnify.ai"
    reg2 = client.post(
        "/api/v1/auth/register",
        json={"email": other_email, "password": "Password123!", "first_name": "Kai", "education_category": "College"},
    )
    other_hdrs = {"Authorization": f"Bearer {reg2.json()['access_token']}"}
    assert client.delete(f"/api/v1/problems/{prob_id}", headers=other_hdrs).status_code == 404

    # 6. Owner delete -> 204
    assert client.delete(f"/api/v1/problems/{prob_id}", headers=hdrs).status_code == 204
