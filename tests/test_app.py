"""Comprehensive tests for Neev (PS-03: Adaptive Tutoring from Past Mistakes)."""

from __future__ import annotations

import os
import uuid
from types import SimpleNamespace
from typing import Any, Dict, List

import pytest
from fastapi.testclient import TestClient

from app.db import init_db
from app.main import app
from app.memory import set_geniffy_client_for_testing


class FakeMemoriesAPI:
    def __init__(self, store: List[Dict[str, Any]]):
        self._store = store

    def add(self, text: str | None = None, *, messages=None, title=None, labels=None, **kwargs):
        content = text or (messages[0]["content"] if messages else "")
        mem_id = len(self._store) + 1
        src_id = f"src_{mem_id}"
        self._store.append({"id": mem_id, "text": content, "title": title, "labels": labels})
        return SimpleNamespace(id=src_id, status="ready")

    def add_file(self, file_obj, *, filename=None, title=None, labels=None, **kwargs):
        mem_id = len(self._store) + 1
        src_id = f"file_{mem_id}"
        self._store.append({"id": mem_id, "text": f"[file:{filename}]", "title": title, "labels": labels})
        return SimpleNamespace(id=src_id, status="ready")

    def correct(self, memory_id: int, text: str):
        for item in self._store:
            if item["id"] == memory_id:
                item["text"] = text
                return {"id": memory_id, "text": text}
        return {"id": memory_id, "text": text}

    def list(self, **kwargs):
        items = [SimpleNamespace(id=m["id"], text=m["text"], kind="fact", created_at="2026-12-17") for m in self._store]
        return SimpleNamespace(items=items)


class FakeSourcesAPI:
    def wait(self, source_id: str, **kwargs):
        return SimpleNamespace(id=source_id, status="ready")


class FakeSpace:
    def __init__(self, store: List[Dict[str, Any]]):
        self._store = store
        self.memories = FakeMemoriesAPI(store)
        self.sources = FakeSourcesAPI()

    def briefing(self, *, project=None, cue: str = "", budget_chars: int = 6000) -> str:
        if not self._store:
            return ""
        return "\n".join(f"- {m['text']}" for m in self._store)

    def context(self, question: str, **kwargs) -> str:
        if not self._store:
            return "Nothing is stored for this student yet."
        return "\n".join(f"- {m['text']}" for m in self._store)

    def search(self, q: str, **kwargs):
        ql = q.lower()
        return [
            SimpleNamespace(id=m["id"], text=m["text"], kind="fact")
            for m in self._store
            if ql in m["text"].lower()
        ]


class FakeGeniffyClient:
    def __init__(self):
        self.spaces: Dict[str, List[Dict[str, Any]]] = {}

    def space(self, name: str) -> FakeSpace:
        if name not in self.spaces:
            self.spaces[name] = []
        return FakeSpace(self.spaces[name])

    def forget_space(self, name: str):
        self.spaces.pop(name, None)
        return {"deleted": name}


@pytest.fixture()
def client(monkeypatch, tmp_path):
    db_file = tmp_path / "test_neev.db"
    monkeypatch.setenv("NEEV_DB_PATH", str(db_file))
    monkeypatch.setenv("GENIFFY_API_KEY", "gnf_live_test_dummy_key")
    monkeypatch.setenv("LLM_PROVIDER", "diagnostic")
    init_db()
    fake = FakeGeniffyClient()
    set_geniffy_client_for_testing(fake)
    with TestClient(app) as tc:
        yield tc, fake
    set_geniffy_client_for_testing(None)


def test_pwa_and_health(client):
    tc, _ = client
    assert tc.get("/api/health").json()["app"] == "Neev"
    assert tc.get("/manifest.json").status_code == 200
    assert tc.get("/sw.js").status_code == 200


def test_auth_signup_login_logout_flow(client):
    tc, _ = client
    signup = tc.post(
        "/api/auth/signup",
        json={
            "name": "Arjun Das",
            "email": "arjun@example.com",
            "password": "password123",
            "student_class": "10",
            "board": "CBSE",
        },
    )
    assert signup.status_code == 200
    token1 = signup.json()["token"]

    # Auto-login check
    me = tc.get("/api/auth/me", headers={"Authorization": f"Bearer {token1}"})
    assert me.status_code == 200
    assert me.json()["user"]["board"] == "CBSE"

    # Logout invalidates token1
    assert tc.post("/api/auth/logout", headers={"Authorization": f"Bearer {token1}"}).status_code == 200
    assert tc.get("/api/auth/me", headers={"Authorization": f"Bearer {token1}"}).status_code == 401

    # Cross-device login issues a fresh token
    login = tc.post(
        "/api/auth/login",
        json={"email": "arjun@example.com", "password": "password123"},
    )
    assert login.status_code == 200
    assert login.json()["user"]["email"] == "arjun@example.com"


def test_board_mark_rules_exact_total_marks_and_timers(client):
    tc, _ = client

    # ICSE excludes 5-mark tier
    icse_meta = tc.get("/api/curriculum/meta", params={"guest_class": "10", "guest_board": "ICSE"})
    assert icse_meta.status_code == 200
    assert 5 not in icse_meta.json()["mark_rules"]["Mathematics"]

    bad_icse_test = tc.post(
        "/api/assessment/test",
        json={
            "subject": "Mathematics",
            "difficulty": "Medium",
            "total_marks": 10,
            "selected_marks": [5],
            "guest_class": "10",
            "guest_board": "ICSE",
        },
    )
    assert bad_icse_test.status_code == 400

    # CBSE allows 5-mark tier and sums cleanly to total_marks=10
    cbse_test = tc.post(
        "/api/assessment/test",
        json={
            "subject": "Mathematics",
            "difficulty": "Medium",
            "total_marks": 10,
            "selected_marks": [1, 2, 3, 5],
            "guest_class": "10",
            "guest_board": "CBSE",
        },
    )
    assert cbse_test.status_code == 200
    qs = cbse_test.json()["questions"]
    assert sum(q["marks"] for q in qs) == 10

    # Difficulty-scaled timer check: Hard < Medium < Easy
    q_easy = tc.post("/api/assessment/quiz", json={"subject": "Mathematics", "difficulty": "Easy", "num_questions": 3}).json()
    q_med = tc.post("/api/assessment/quiz", json={"subject": "Mathematics", "difficulty": "Medium", "num_questions": 3}).json()
    q_hard = tc.post("/api/assessment/quiz", json={"subject": "Mathematics", "difficulty": "Hard", "num_questions": 3}).json()
    assert q_hard["duration_seconds"] < q_med["duration_seconds"] < q_easy["duration_seconds"]

    # Mock test paper
    mock = tc.post(
        "/api/assessment/mock",
        json={"subject": "Mathematics", "guest_class": "10", "guest_board": "CBSE"},
    )
    assert mock.status_code == 200
    assert len(mock.json()["sections"]) >= 4


def test_save_return_retrieve_continue_pdfs_pyqs_and_guest(client):
    tc, fake = client

    # Sign up Riya (CBSE Class 10)
    signup = tc.post(
        "/api/auth/signup",
        json={
            "name": "Riya Sen",
            "email": "riya@example.com",
            "password": "password123",
            "student_class": "10",
            "board": "CBSE",
        },
    )
    token = signup.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    student_id = signup.json()["user"]["student_id"]

    # 1. SAVE: Wrong answer in assessment saves mistake to Geniffy & updates Lesson Plan
    submit = tc.post(
        "/api/assessment/submit",
        headers=headers,
        json={
            "mode": "quiz",
            "subject": "Mathematics",
            "items": [
                {"question_id": "m_alg_1m_e", "selected_answer": "-2", "marks": 1},
            ],
        },
    )
    assert submit.status_code == 200
    data = submit.json()
    assert data["saved_to_memory"] is True
    assert data["reviewed_questions"][0]["is_correct"] is False
    assert any(p["status"] == "needs_remediation" for p in data["lesson_plan"])
    assert len(fake.spaces[f"user_{student_id}"]) == 1

    # 2 & 3. RETURN & RETRIEVE + CONTINUE: Next lesson & Revision PDF badge
    lesson = tc.post("/api/lesson/plan", headers=headers, json={"subject": "Mathematics"})
    assert lesson.status_code == 200
    assert lesson.json()["has_memory"] is True

    rev = tc.get("/api/revision/topics", headers=headers)
    assert rev.status_code == 200
    assert rev.json()["topics"][0]["needs_revision"] is True
    assert "suggested_questions" in rev.json()["topics"][0]
    assert len(rev.json()["topics"][0]["suggested_questions"]) >= 1

    # Ephemeral Doubt Solver (multipart/form-data with optional image, never saved to Geniffy)
    mem_count_before = len(fake.spaces[f"user_{student_id}"])
    doubt = tc.post(
        "/api/doubt-solver",
        headers=headers,
        data={"question": "Why do we flip the sign when transposing -7?", "lang": "bn"},
        files={"image": ("q.png", b"\x89PNG\r\n\x1a\nfake", "image/png")},
    )
    assert doubt.status_code == 200
    assert doubt.json()["ephemeral"] is True
    assert len(fake.spaces[f"user_{student_id}"]) == mem_count_before

    # Auto-mastery after 2 consecutive right answers on same topic
    for _ in range(2):
        ok_resp = tc.post(
            "/api/practice/submit",
            headers=headers,
            json={
                "question_id": "m_alg_1m_e",
                "student_answer": "12",
                "student_reasoning": "3x - 2x = 5 + 7 = 12",
                "lang": "bn",
            },
        )
        assert ok_resp.status_code == 200
    assert any("MASTERED:" in item["text"] for item in fake.spaces[f"user_{student_id}"])

    # Teacher / Batch View & Shared Batch Upload (memories.add_file)
    teacher = tc.get("/api/teacher/misconceptions")
    assert teacher.status_code == 200
    assert len(teacher.json()["misconceptions"]) >= 1

    batch_up = tc.post(
        "/api/teacher/batch-upload",
        data={"batch_name": "kolkata_cl10"},
        files={"file": ("notes.txt", b"Quadratic formula notes", "text/plain")},
    )
    assert batch_up.status_code == 200
    assert batch_up.json()["space"] == "batch_kolkata_cl10"

    pdf_resp = tc.get(rev.json()["topics"][0]["pdf_url"])
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF")

    # PYQs for Class 10
    pyqs = tc.get("/api/pyqs", headers=headers)
    assert pyqs.status_code == 200
    assert pyqs.json()["pyqs_available"] is True
    assert len(pyqs.json()["questions"]) >= 1

    # Memory correct & forget
    assert tc.post(
        "/api/memory/correct",
        headers=headers,
        json={"memory_id": 1, "corrected_text": "Mastered sign-flip transposition"},
    ).status_code == 200
    assert tc.delete("/api/memory/forget", headers=headers).status_code == 200
    assert f"user_{student_id}" not in fake.spaces

    # Guest mode does NOT save to Geniffy
    guest_submit = tc.post(
        "/api/assessment/submit",
        json={
            "mode": "quiz",
            "subject": "Mathematics",
            "items": [{"question_id": "m_alg_1m_e", "selected_answer": "-2", "marks": 1}],
            "guest_class": "10",
            "guest_board": "CBSE",
        },
    )
    assert guest_submit.status_code == 200
    assert guest_submit.json()["saved_to_memory"] is False


def test_handwritten_gate_and_mistake_habits_grouping(client):
    tc, fake = client

    signup = tc.post(
        "/api/auth/signup",
        json={
            "name": "Dev Sen",
            "email": "dev@example.com",
            "password": "password123",
            "student_class": "10",
            "board": "CBSE",
        },
    )
    assert signup.status_code == 200
    token = signup.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    student_id = signup.json()["user"]["student_id"]

    # 1. Non-handwritten image MUST be rejected and NOT saved to Geniffy
    bad_img = tc.post(
        "/api/lesson/check-answer",
        headers=headers,
        data={"question_id": "m_alg_1m_e", "typed_answer": "-2"},
        files={"image": ("typed_screenshot.png", b"\x89PNG\r\n\x1a\n1234567890", "image/png")},
    )
    assert bad_img.status_code == 400
    assert "Non-handwritten answer not acceptable" in bad_img.json()["detail"]
    assert len(fake.spaces.get(f"user_{student_id}", [])) == 0

    # 2. Valid handwritten photo accepted, analyzed, and saved
    good_handwritten = tc.post(
        "/api/lesson/check-answer",
        headers=headers,
        data={"question_id": "m_alg_1m_e", "typed_answer": "-2", "student_reasoning": "5 - 7 = -2"},
        files={"image": ("notebook_solution.jpg", b"\xff\xd8\xff\xe0fakejpegbytes123", "image/jpeg")},
    )
    assert good_handwritten.status_code == 200
    assert good_handwritten.json()["handwriting_verified"] is True
    assert good_handwritten.json()["is_correct"] is False
    assert len(fake.spaces[f"user_{student_id}"]) == 1

    # 3. Grouping repeated mistakes into Mistake Habits vs one-off into Small Mistakes
    from app.memory import save_mistake_attempt

    for q_text in ["Differentiate x^2 + 3x", "Find d/dx of x^2 - 5"]:
        save_mistake_attempt(
            student_id,
            student_class="10",
            board="CBSE",
            subject="Mathematics",
            topic="Calculus",
            question_prompt=q_text,
            student_answer="x",
            student_reasoning="dropped power 2",
            is_correct=False,
            mistake_category="formula_mixup",
            mistake_tag="power_rule_derivative",
            why_wrong="Forgot to multiply by exponent 2 in d/dx(x^2) = 2x.",
            mistake_pattern="(d/dx) x^2 = x",
        )

    recall_resp = tc.get("/api/memory/recall", headers=headers)
    assert recall_resp.status_code == 200
    body = recall_resp.json()
    assert len(body["mistake_habits"]) == 1
    habit = body["mistake_habits"][0]
    assert "(d/dx) x^2 = x" in habit["heading"]
    assert habit["count"] == 2
    assert len(habit["ways_to_reduce"]) >= 1
    assert len(habit["mistakes"]) == 2

    # One-off sign_flip_transposition mistake stays in Small Mistakes
    assert len(body["small_mistakes"]) == 1
    assert "sign flip transposition" in body["small_mistakes"][0]["heading"].lower()


@pytest.mark.skipif(
    not os.getenv("GENIFFY_API_KEY") or os.getenv("GENIFFY_API_KEY", "").endswith("your_key_here"),
    reason="Live GENIFFY_API_KEY not set",
)
def test_live_geniffy_round_trip():
    """Live Geniffy check: add -> wait -> briefing -> forget_space."""
    from geniffy import Geniffy

    set_geniffy_client_for_testing(None)
    test_space = f"user_neev_test_{uuid.uuid4().hex[:8]}"
    live_client = Geniffy()
    mem = live_client.space(test_space)
    try:
        src = mem.memories.add(
            messages=[
                {
                    "role": "user",
                    "content": "[CBSE Class 10 | Mathematics | Linear Equations] Got 3x - 7 = 2x + 5 wrong (answered -2) because I forgot to flip the sign when transposing -7.",
                }
            ]
        )
        mem.sources.wait(src.id, timeout=90.0, interval=2.0)
        briefing = mem.briefing(cue="linear equations sign flip mistake")
        assert briefing and ("sign" in briefing.lower() or "transpos" in briefing.lower() or "7" in briefing)
    finally:
        live_client.forget_space(test_space)
