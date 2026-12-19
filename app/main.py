"""FastAPI application for Neev (PS-03: Adaptive Tutoring from Past Mistakes)."""

from __future__ import annotations

import base64
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.assessments import (
    generate_mock_test,
    generate_quiz,
    generate_test,
    grade_assessment,
)
from app.auth import (
    authenticate_user,
    extract_bearer_token,
    hash_password,
    issue_session_token,
    logout_token,
    require_authenticated_user,
    resolve_optional_user,
)
from app.config import get_settings
from app.curriculum import (
    BOARDS,
    CLASSES,
    REVISION_TOPICS,
    SUBJECTS,
    get_allowed_marks,
    get_question_by_id,
    get_questions_for_profile,
    get_revision_topic,
    get_topics_for_profile,
)
from app.db import (
    create_user,
    get_batch_misconceptions,
    get_lesson_plan,
    get_recent_attempts,
    init_db,
)
from app.memory import (
    MemoryNotConfiguredError,
    MemoryServiceError,
    correct_student_memory,
    forget,
    get_grouped_mistake_memory,
    get_student_memory_profile,
    search_student_memories,
    upload_batch_syllabus_file,
)
from app.pdf_gen import build_revision_pdf
from app.tutor import (
    NON_HANDWRITTEN_MESSAGE,
    evaluate_and_remember,
    generate_adaptive_lesson,
    solve_ephemeral_doubt,
    verify_handwritten_image,
)

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Neev — Adaptive Tutoring from Past Mistakes",
    description="Buildathon 2026 PS-03 powered by Geniffy memory",
    version="2.0.0",
    lifespan=lifespan,
)

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


# --- Request Models ---

class SignUpRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    email: str = Field(..., min_length=4, max_length=120)
    password: str = Field(..., min_length=6, max_length=128)
    student_class: str = Field(..., pattern="^(9|10|11|12)$")
    board: str = Field(..., pattern="^(CBSE|ICSE|State Board)$")


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=4, max_length=120)
    password: str = Field(..., min_length=1, max_length=128)


class PracticeSubmitRequest(BaseModel):
    question_id: str = Field(..., min_length=1)
    student_answer: str = Field(..., min_length=1)
    student_reasoning: str = Field(default="")
    wait_for_learning: bool = Field(default=False)
    lang: str = Field(default="en")
    guest_class: Optional[str] = Field(default="10")
    guest_board: Optional[str] = Field(default="CBSE")


class LessonPlanRequest(BaseModel):
    subject: Optional[str] = Field(default=None)
    lang: str = Field(default="en")
    guest_class: Optional[str] = Field(default="10")
    guest_board: Optional[str] = Field(default="CBSE")


class DoubtSolveRequest(BaseModel):
    question_text: str = Field(default="")
    image_data_url: Optional[str] = Field(default=None)
    guest_class: Optional[str] = Field(default="10")
    guest_board: Optional[str] = Field(default="CBSE")


class QuizGenerateRequest(BaseModel):
    subject: str = Field(...)
    difficulty: str = Field(..., pattern="^(Easy|Medium|Hard)$")
    num_questions: int = Field(..., ge=1, le=20)
    guest_class: Optional[str] = Field(default="10")
    guest_board: Optional[str] = Field(default="CBSE")


class TestGenerateRequest(BaseModel):
    subject: str = Field(...)
    difficulty: str = Field(..., pattern="^(Easy|Medium|Hard)$")
    total_marks: int = Field(..., ge=1, le=50)
    selected_marks: List[int] = Field(default_factory=list)
    guest_class: Optional[str] = Field(default="10")
    guest_board: Optional[str] = Field(default="CBSE")


class MockGenerateRequest(BaseModel):
    subject: str = Field(...)
    guest_class: Optional[str] = Field(default="10")
    guest_board: Optional[str] = Field(default="CBSE")


class AssessmentSubmitItem(BaseModel):
    question_id: str
    selected_answer: str = ""
    marks: int = 1


class AssessmentSubmitRequest(BaseModel):
    mode: str = Field(..., pattern="^(quiz|test|mock)$")
    subject: str = Field(...)
    items: List[AssessmentSubmitItem]
    guest_class: Optional[str] = Field(default="10")
    guest_board: Optional[str] = Field(default="CBSE")


class CorrectMemoryRequest(BaseModel):
    memory_id: int
    corrected_text: str = Field(..., min_length=3)


def _handle_error(exc: Exception) -> HTTPException:
    if isinstance(exc, MemoryNotConfiguredError):
        return HTTPException(status_code=503, detail=str(exc))
    if isinstance(exc, ValueError):
        return HTTPException(status_code=400, detail=str(exc))
    if isinstance(exc, MemoryServiceError):
        return HTTPException(status_code=502, detail=str(exc))
    return HTTPException(status_code=500, detail=str(exc))


def _resolve_profile(
    user: Optional[Dict[str, Any]],
    guest_class: Optional[str],
    guest_board: Optional[str],
) -> tuple[str, str]:
    if user is not None:
        return str(user["student_class"]), str(user["board"])
    cls = str(guest_class or "10")
    brd = str(guest_board or "CBSE")
    if cls not in CLASSES:
        cls = "10"
    if brd not in BOARDS:
        brd = "CBSE"
    return cls, brd


# --- PWA & Root ---

@app.get("/")
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/manifest.json")
async def manifest() -> FileResponse:
    return FileResponse(STATIC_DIR / "manifest.json", media_type="application/manifest+json")


@app.get("/sw.js")
async def service_worker() -> FileResponse:
    return FileResponse(STATIC_DIR / "sw.js", media_type="application/javascript")


@app.get("/api/health")
async def health() -> dict:
    settings = get_settings()
    return {
        "status": "ok",
        "app": "Neev",
        "geniffy_configured": settings.geniffy_configured,
        "llm_provider": settings.active_llm_provider,
    }


# --- Authentication ---

@app.post("/api/auth/signup")
async def signup(req: SignUpRequest) -> dict:
    try:
        initial_topics = get_topics_for_profile(req.student_class, req.board)
        user = create_user(
            name=req.name,
            email=req.email,
            password_hash=hash_password(req.password),
            student_class=req.student_class,
            board=req.board,
            initial_topics=initial_topics,
        )
        session = issue_session_token(user["id"])
        safe_user = dict(user)
        safe_user.pop("password_hash", None)
        return {"user": safe_user, "token": session["token"], "expires_at": session["expires_at"]}
    except Exception as exc:
        raise _handle_error(exc) from exc


@app.post("/api/auth/login")
async def login(req: LoginRequest) -> dict:
    user = authenticate_user(req.email, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    session = issue_session_token(user["id"])
    return {"user": user, "token": session["token"], "expires_at": session["expires_at"]}


@app.get("/api/auth/me")
async def auth_me(user: Dict[str, Any] = Depends(require_authenticated_user)) -> dict:
    return {
        "user": user,
        "lesson_plan": get_lesson_plan(user["id"]),
        "recent_attempts": get_recent_attempts(user["id"]),
    }


@app.post("/api/auth/logout")
async def auth_logout(authorization: Optional[str] = Header(default=None)) -> dict:
    token = extract_bearer_token(authorization)
    if token:
        logout_token(token)
    return {"logged_out": True}


# --- Syllabus, Board Rules, Next Lesson & Practice ---

@app.get("/api/curriculum/meta")
async def curriculum_meta(
    user: Optional[Dict[str, Any]] = Depends(resolve_optional_user),
    guest_class: Optional[str] = Query(default="10"),
    guest_board: Optional[str] = Query(default="CBSE"),
) -> dict:
    cls, brd = _resolve_profile(user, guest_class, guest_board)
    mark_rules = {subj: get_allowed_marks(brd, subj) for subj in SUBJECTS}
    return {
        "student_class": cls,
        "board": brd,
        "subjects": SUBJECTS,
        "mark_rules": mark_rules,
        "topics": get_topics_for_profile(cls, brd),
    }


@app.post("/api/doubt-solver")
async def doubt_solver_multipart(
    question: str = Form(default=""),
    image: Optional[UploadFile] = File(default=None),
    lang: str = Form(default="en"),
    guest_class: Optional[str] = Form(default="10"),
    guest_board: Optional[str] = Form(default="CBSE"),
    user: Optional[Dict[str, Any]] = Depends(resolve_optional_user),
) -> dict:
    """Ephemeral Doubt Solver accepting multipart/form-data (question + optional image)."""
    cls, brd = _resolve_profile(user, guest_class, guest_board)
    image_data_url: Optional[str] = None
    if image is not None and image.filename:
        raw_bytes = await image.read()
        if raw_bytes:
            mime = image.content_type or "image/png"
            b64 = base64.b64encode(raw_bytes).decode("ascii")
            image_data_url = f"data:{mime};base64,{b64}"
    try:
        return await solve_ephemeral_doubt(
            student_class=cls,
            board=brd,
            question_text=question,
            image_data_url=image_data_url,
            lang=lang,
        )
    except Exception as exc:
        raise _handle_error(exc) from exc


@app.post("/api/doubt/solve")
async def doubt_solve(
    req: DoubtSolveRequest,
    user: Optional[Dict[str, Any]] = Depends(resolve_optional_user),
) -> dict:
    """Ephemeral Doubt Solver scoped to active Class & Board (never saved to DB or Geniffy)."""
    cls, brd = _resolve_profile(user, req.guest_class, req.guest_board)
    try:
        return await solve_ephemeral_doubt(
            student_class=cls,
            board=brd,
            question_text=req.question_text,
            image_data_url=req.image_data_url,
        )
    except Exception as exc:
        raise _handle_error(exc) from exc


@app.post("/api/lesson/plan")
async def lesson_plan(
    req: LessonPlanRequest,
    user: Optional[Dict[str, Any]] = Depends(resolve_optional_user),
) -> dict:
    cls, brd = _resolve_profile(user, req.guest_class, req.guest_board)
    try:
        return await generate_adaptive_lesson(
            user=user,
            student_class=cls,
            board=brd,
            subject=req.subject,
            lang=req.lang,
        )
    except Exception as exc:
        raise _handle_error(exc) from exc


@app.post("/api/lesson/check-answer")
async def lesson_check_answer(
    question_id: str = Form(...),
    typed_answer: str = Form(default=""),
    student_reasoning: str = Form(default=""),
    image: Optional[UploadFile] = File(default=None),
    lang: str = Form(default="en"),
    guest_class: Optional[str] = Form(default="10"),
    guest_board: Optional[str] = Form(default="CBSE"),
    user: Optional[Dict[str, Any]] = Depends(resolve_optional_user),
) -> dict:
    """Validate handwritten image (rejecting non-handwritten work), then evaluate & save."""
    q = get_question_by_id(question_id)
    if not q:
        raise HTTPException(status_code=404, detail="Question not found.")

    extracted_from_image = ""
    handwriting_check = None
    if image is not None and image.filename:
        raw_bytes = await image.read()
        if not raw_bytes:
            raise HTTPException(status_code=400, detail=NON_HANDWRITTEN_MESSAGE)
        mime = image.content_type or "image/png"
        b64 = base64.b64encode(raw_bytes).decode("ascii")
        image_data_url = f"data:{mime};base64,{b64}"
        handwriting_check = await verify_handwritten_image(image_data_url, filename=image.filename)
        if not handwriting_check.get("is_handwritten"):
            # Do NOT save rejected non-handwritten images as attempts or mistakes
            raise HTTPException(status_code=400, detail=NON_HANDWRITTEN_MESSAGE)
        extracted_from_image = handwriting_check.get("extracted_answer", "").strip()

    final_answer = (typed_answer or "").strip() or extracted_from_image
    if not final_answer:
        raise HTTPException(
            status_code=400,
            detail="Handwritten image accepted, but we could not read a final answer. Please type your final answer below.",
        )

    cls, brd = _resolve_profile(user, guest_class, guest_board)
    try:
        result = await evaluate_and_remember(
            user=user,
            student_class=cls,
            board=brd,
            question=q,
            student_answer=final_answer,
            student_reasoning=student_reasoning or ("Submitted via handwritten photo" if handwriting_check else ""),
            lang=lang,
        )
        result["handwriting_verified"] = bool(handwriting_check)
        result["submitted_answer"] = final_answer
        return result
    except Exception as exc:
        raise _handle_error(exc) from exc


@app.post("/api/practice/submit")
async def practice_submit(
    req: PracticeSubmitRequest,
    user: Optional[Dict[str, Any]] = Depends(resolve_optional_user),
) -> dict:
    q = get_question_by_id(req.question_id)
    if not q:
        raise HTTPException(status_code=404, detail="Question not found.")
    cls, brd = _resolve_profile(user, req.guest_class, req.guest_board)
    try:
        return await evaluate_and_remember(
            user=user,
            student_class=cls,
            board=brd,
            question=q,
            student_answer=req.student_answer,
            student_reasoning=req.student_reasoning,
            wait_for_learning=req.wait_for_learning,
            lang=req.lang,
        )
    except Exception as exc:
        raise _handle_error(exc) from exc


# --- Revision Tab (Topic PDFs) ---

@app.get("/api/revision/topics")
async def revision_topics(
    user: Optional[Dict[str, Any]] = Depends(resolve_optional_user),
    guest_class: Optional[str] = Query(default="10"),
    guest_board: Optional[str] = Query(default="CBSE"),
) -> dict:
    cls, brd = _resolve_profile(user, guest_class, guest_board)
    plan_map: Dict[str, Dict[str, Any]] = {}
    if user is not None:
        for item in get_lesson_plan(user["id"]):
            plan_map[item["topic"].lower()] = item

    topics_out = []
    all_profile_qs = get_questions_for_profile(student_class=cls, board=brd)
    for rt in REVISION_TOPICS:
        if cls in rt.class_bands and brd in rt.boards:
            plan_item = plan_map.get(rt.topic.lower())
            needs_revision = bool(plan_item and plan_item["status"] == "needs_remediation")
            topic_qs = [
                {
                    "id": q.id,
                    "subject": q.subject,
                    "topic": q.topic,
                    "marks": q.marks,
                    "difficulty": q.difficulty,
                    "prompt": q.prompt,
                    "options": q.options,
                }
                for q in all_profile_qs
                if q.subject == rt.subject and q.topic == rt.topic
            ]
            topics_out.append(
                {
                    "id": rt.id,
                    "subject": rt.subject,
                    "topic": rt.topic,
                    "summary": rt.summary,
                    "needs_revision": needs_revision,
                    "priority_score": plan_item["priority_score"] if plan_item else 50,
                    "mistake_note": plan_item["last_mistake_reason"] if plan_item else "",
                    "pdf_url": f"/api/revision/pdf/{rt.id}?student_class={cls}&board={brd}",
                    "suggested_questions": topic_qs,
                }
            )
    topics_out.sort(key=lambda t: (not t["needs_revision"], -t["priority_score"]))
    return {"student_class": cls, "board": brd, "topics": topics_out}


@app.get("/api/revision/pdf/{topic_id}")
async def revision_pdf(
    topic_id: str,
    student_class: str = Query(default="10"),
    board: str = Query(default="CBSE"),
    download: bool = Query(default=False),
) -> Response:
    rt = get_revision_topic(topic_id)
    if not rt:
        raise HTTPException(status_code=404, detail="Revision topic not found.")
    pdf_bytes = build_revision_pdf(rt, student_class, board)
    disposition = "attachment" if download else "inline"
    filename = f"Neev_{board.replace(' ', '_')}_Class{student_class}_{rt.id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'{disposition}; filename="{filename}"'},
    )


# --- PYQs (Class 10 & Class 12) ---

@app.get("/api/pyqs")
async def list_pyqs(
    user: Optional[Dict[str, Any]] = Depends(resolve_optional_user),
    subject: Optional[str] = Query(default=None),
    guest_class: Optional[str] = Query(default="10"),
    guest_board: Optional[str] = Query(default="CBSE"),
) -> dict:
    cls, brd = _resolve_profile(user, guest_class, guest_board)
    available = cls in ("10", "12")
    qs = (
        get_questions_for_profile(
            student_class=cls,
            board=brd,
            subject=subject,
            pyq_only=True,
        )
        if available
        else []
    )
    return {
        "student_class": cls,
        "board": brd,
        "pyqs_available": available,
        "questions": [
            {
                "id": q.id,
                "subject": q.subject,
                "topic": q.topic,
                "marks": q.marks,
                "difficulty": q.difficulty,
                "pyq_year": q.pyq_year,
                "pyq_board_label": q.pyq_board_label,
                "prompt": q.prompt,
                "options": q.options,
            }
            for q in qs
        ],
    }


# --- Quiz, Test & Mock Test ---

@app.post("/api/assessment/quiz")
async def start_quiz(
    req: QuizGenerateRequest,
    user: Optional[Dict[str, Any]] = Depends(resolve_optional_user),
) -> dict:
    cls, brd = _resolve_profile(user, req.guest_class, req.guest_board)
    try:
        return generate_quiz(
            student_class=cls,
            board=brd,
            subject=req.subject,
            difficulty=req.difficulty,
            num_questions=req.num_questions,
        )
    except Exception as exc:
        raise _handle_error(exc) from exc


@app.post("/api/assessment/test")
async def start_test(
    req: TestGenerateRequest,
    user: Optional[Dict[str, Any]] = Depends(resolve_optional_user),
) -> dict:
    cls, brd = _resolve_profile(user, req.guest_class, req.guest_board)
    try:
        return generate_test(
            student_class=cls,
            board=brd,
            subject=req.subject,
            difficulty=req.difficulty,
            total_marks=req.total_marks,
            selected_marks=req.selected_marks,
        )
    except Exception as exc:
        raise _handle_error(exc) from exc


@app.post("/api/assessment/mock")
async def start_mock(
    req: MockGenerateRequest,
    user: Optional[Dict[str, Any]] = Depends(resolve_optional_user),
) -> dict:
    cls, brd = _resolve_profile(user, req.guest_class, req.guest_board)
    try:
        return generate_mock_test(
            student_class=cls,
            board=brd,
            subject=req.subject,
        )
    except Exception as exc:
        raise _handle_error(exc) from exc


@app.post("/api/assessment/submit")
async def submit_assessment(
    req: AssessmentSubmitRequest,
    user: Optional[Dict[str, Any]] = Depends(resolve_optional_user),
) -> dict:
    cls, brd = _resolve_profile(user, req.guest_class, req.guest_board)
    try:
        return grade_assessment(
            user=user,
            student_class=cls,
            board=brd,
            mode=req.mode,
            subject=req.subject,
            items=[item.model_dump() for item in req.items],
        )
    except Exception as exc:
        raise _handle_error(exc) from exc


# --- Student Memory Controls (Signed-in only) ---

@app.get("/api/memory/recall")
async def recall_memory(
    q: Optional[str] = Query(default=None),
    user: Dict[str, Any] = Depends(require_authenticated_user),
) -> dict:
    try:
        grouped = get_grouped_mistake_memory(user["student_id"])
        hits = search_student_memories(user["student_id"], q) if q else []
        return {
            "context": grouped["context"],
            "habit_threshold": grouped["habit_threshold"],
            "mistake_habits": grouped["mistake_habits"],
            "small_mistakes": grouped["small_mistakes"],
            "memories": grouped["memories"],
            "search_hits": hits,
        }
    except Exception as exc:
        raise _handle_error(exc) from exc


@app.post("/api/memory/correct")
async def correct_memory(
    req: CorrectMemoryRequest,
    user: Dict[str, Any] = Depends(require_authenticated_user),
) -> dict:
    try:
        return correct_student_memory(
            user["student_id"],
            req.memory_id,
            req.corrected_text,
        )
    except Exception as exc:
        raise _handle_error(exc) from exc


@app.delete("/api/memory/forget")
async def forget_memory(
    user: Dict[str, Any] = Depends(require_authenticated_user),
) -> dict:
    try:
        return forget(user["student_id"])
    except Exception as exc:
        raise _handle_error(exc) from exc


# --- Teacher / Batch View ---

@app.get("/api/teacher/misconceptions")
async def teacher_misconceptions(
    student_class: Optional[str] = Query(default=None),
    board: Optional[str] = Query(default=None),
) -> dict:
    """Aggregate common misconceptions across students in a batch (grouped by reason/topic)."""
    return {
        "misconceptions": get_batch_misconceptions(student_class=student_class, board=board),
    }


@app.post("/api/teacher/batch-upload")
async def teacher_batch_upload(
    batch_name: str = Form(...),
    file: UploadFile = File(...),
) -> dict:
    """Upload syllabus/notes once into a shared Geniffy batch space (`batch_<name>`)."""
    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    try:
        return upload_batch_syllabus_file(
            batch_name,
            raw_bytes,
            filename=file.filename or "syllabus_notes.txt",
            title=f"Batch {batch_name}: {file.filename}",
        )
    except Exception as exc:
        raise _handle_error(exc) from exc
