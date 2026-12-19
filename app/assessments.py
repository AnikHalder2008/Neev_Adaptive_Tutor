"""Assessment generator and grader for Quiz, Test (exact total marks), and Mock Test modes."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.curriculum import (
    MISTAKE_CATEGORIES,
    Question,
    diagnose_answer,
    get_allowed_marks,
    get_mock_paper_blueprint,
    get_question_by_id,
    get_questions_for_profile,
)
from app.db import record_attempt, record_misconception_progress, update_lesson_plan_from_performance
from app.memory import mark_misconception_mastered, save_mistake_attempt

QUIZ_SEC_PER_QUESTION = {"Easy": 105, "Medium": 75, "Hard": 45}
TEST_SEC_PER_MARK = {"Easy": 120, "Medium": 90, "Hard": 60}


def compute_duration_seconds(
    *,
    mode: str,
    difficulty: str,
    question_count: int,
    total_marks: int,
    mock_duration_minutes: int = 45,
) -> int:
    diff = difficulty if difficulty in QUIZ_SEC_PER_QUESTION else "Medium"
    if mode == "quiz":
        return max(60, question_count * QUIZ_SEC_PER_QUESTION[diff])
    if mode == "test":
        return max(60, total_marks * TEST_SEC_PER_MARK[diff])
    return max(300, mock_duration_minutes * 60)


def _select_questions_for_exact_marks(
    pool: List[Question],
    target_marks: int,
    allowed_tiers: List[int],
) -> List[Question]:
    """Select questions whose mark values sum cleanly to target_marks."""
    filtered = [q for q in pool if q.marks in allowed_tiers]
    if not filtered:
        return []

    # Try subset-sum without replacement first
    dp: Dict[int, List[Question]] = {0: []}
    for q in filtered:
        new_entries = {}
        for s, chosen in dp.items():
            ns = s + q.marks
            if ns <= target_marks and ns not in dp:
                new_entries[ns] = chosen + [q]
        dp.update(new_entries)
        if target_marks in dp:
            return dp[target_marks]

    # If exact sum without replacement isn't possible (small pool), allow controlled reuse
    # using highest-priority mark tiers first, finishing with 1-mark or exact remainder.
    tiers_desc = sorted(
        {q.marks for q in filtered},
        reverse=True,
    )
    by_mark: Dict[int, List[Question]] = {
        m: [q for q in filtered if q.marks == m] for m in tiers_desc
    }

    chosen: List[Question] = []
    remaining = target_marks

    def backtrack(rem: int) -> bool:
        if rem == 0:
            return True
        for m in tiers_desc:
            if m <= rem and by_mark.get(m):
                # Prefer questions not yet chosen
                unused = [q for q in by_mark[m] if q not in chosen]
                pick = unused[0] if unused else by_mark[m][0]
                chosen.append(pick)
                if backtrack(rem - m):
                    return True
                chosen.pop()
        return False

    if backtrack(remaining):
        return chosen
    return []


def generate_quiz(
    *,
    student_class: str,
    board: str,
    subject: str,
    difficulty: str,
    num_questions: int,
) -> Dict[str, Any]:
    pool = get_questions_for_profile(
        student_class=student_class,
        board=board,
        subject=subject,
        difficulty=difficulty,
    )
    if len(pool) < num_questions:
        # Broaden across difficulties within same class/board/subject
        broader = get_questions_for_profile(
            student_class=student_class,
            board=board,
            subject=subject,
        )
        for q in broader:
            if q not in pool:
                pool.append(q)
    if len(pool) < num_questions:
        # Broaden across class bands within same board/subject if still short
        all_subj = [
            q for q in get_questions_for_profile(student_class="10", board=board, subject=subject)
            + get_questions_for_profile(student_class="12", board=board, subject=subject)
            if q not in pool
        ]
        pool.extend(all_subj)

    selected = pool[:num_questions]
    total_marks = sum(q.marks for q in selected)
    duration = compute_duration_seconds(
        mode="quiz",
        difficulty=difficulty,
        question_count=len(selected),
        total_marks=total_marks,
    )
    return {
        "mode": "quiz",
        "board": board,
        "student_class": student_class,
        "subject": subject,
        "difficulty": difficulty,
        "total_marks": total_marks,
        "duration_seconds": duration,
        "questions": [_serialize_q(q, idx + 1) for idx, q in enumerate(selected)],
    }


def generate_test(
    *,
    student_class: str,
    board: str,
    subject: str,
    difficulty: str,
    total_marks: int,
    selected_marks: List[int],
) -> Dict[str, Any]:
    allowed = get_allowed_marks(board, subject)
    invalid = [m for m in selected_marks if m not in allowed]
    if invalid:
        raise ValueError(
            f"Mark tier(s) {invalid} are not valid for {board} {subject}. Allowed: {allowed}"
        )
    tiers = selected_marks or allowed

    pool = get_questions_for_profile(
        student_class=student_class,
        board=board,
        subject=subject,
        difficulty=difficulty,
    )
    broader = get_questions_for_profile(
        student_class=student_class,
        board=board,
        subject=subject,
    )
    for q in broader:
        if q not in pool:
            pool.append(q)
    if not pool:
        pool = (
            get_questions_for_profile(student_class="10", board=board, subject=subject)
            + get_questions_for_profile(student_class="12", board=board, subject=subject)
        )

    selected = _select_questions_for_exact_marks(pool, total_marks, tiers)
    if not selected or sum(q.marks for q in selected) != total_marks:
        raise ValueError(
            f"Could not compose an exact {total_marks}-mark test using mark tiers {tiers}."
        )

    duration = compute_duration_seconds(
        mode="test",
        difficulty=difficulty,
        question_count=len(selected),
        total_marks=total_marks,
    )
    return {
        "mode": "test",
        "board": board,
        "student_class": student_class,
        "subject": subject,
        "difficulty": difficulty,
        "total_marks": total_marks,
        "allowed_marks": allowed,
        "selected_marks": tiers,
        "duration_seconds": duration,
        "questions": [_serialize_q(q, idx + 1) for idx, q in enumerate(selected)],
    }


def generate_mock_test(
    *,
    student_class: str,
    board: str,
    subject: str,
) -> Dict[str, Any]:
    blueprint = get_mock_paper_blueprint(board, student_class, subject)
    pool = get_questions_for_profile(
        student_class=student_class,
        board=board,
        subject=subject,
    )
    if not pool:
        pool = (
            get_questions_for_profile(student_class="10", board=board, subject=subject)
            + get_questions_for_profile(student_class="12", board=board, subject=subject)
        )

    sections_out = []
    flat_questions = []
    q_num = 1
    for sec in blueprint["sections"]:
        sec_marks = sec["marks"]
        sec_count = sec["count"]
        matching = [q for q in pool if q.marks == sec_marks]
        if not matching:
            matching = pool
        sec_qs = []
        for i in range(sec_count):
            picked = matching[i % len(matching)]
            serialized = _serialize_q(picked, q_num, section=sec["name"], override_marks=sec_marks)
            sec_qs.append(serialized)
            flat_questions.append(serialized)
            q_num += 1
        sections_out.append(
            {
                "name": sec["name"],
                "marks_each": sec_marks,
                "questions": sec_qs,
            }
        )

    total_marks = sum(q["marks"] for q in flat_questions)
    duration = compute_duration_seconds(
        mode="mock",
        difficulty="Medium",
        question_count=len(flat_questions),
        total_marks=total_marks,
        mock_duration_minutes=blueprint["duration_minutes"],
    )
    return {
        "mode": "mock",
        "paper_title": blueprint["paper_title"],
        "board": board,
        "student_class": student_class,
        "subject": subject,
        "total_marks": total_marks,
        "duration_seconds": duration,
        "sections": sections_out,
        "questions": flat_questions,
    }


def _serialize_q(
    q: Question,
    number: int,
    *,
    section: Optional[str] = None,
    override_marks: Optional[int] = None,
) -> Dict[str, Any]:
    return {
        "number": number,
        "id": q.id,
        "subject": q.subject,
        "topic": q.topic,
        "marks": override_marks if override_marks is not None else q.marks,
        "difficulty": q.difficulty,
        "q_type": q.q_type,
        "prompt": q.prompt,
        "options": q.options,
        "section": section,
    }


def grade_assessment(
    *,
    user: Optional[Dict[str, Any]],
    student_class: str,
    board: str,
    mode: str,
    subject: str,
    items: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Grade Quiz, Test, or Mock Test; save mistakes to Geniffy & update Lesson Plan."""
    reviewed: List[Dict[str, Any]] = []
    score = 0
    total_marks = 0
    correct_count = 0
    topic_updates: List[Dict[str, Any]] = []
    mistake_reasons: List[str] = []

    for item in items:
        qid = item["question_id"]
        selected_answer = item.get("selected_answer", "") or ""
        q_marks = int(item.get("marks") or 1)
        q = get_question_by_id(qid)
        if not q:
            continue

        total_marks += q_marks
        diag = diagnose_answer(q, selected_answer)
        if diag["is_correct"]:
            score += q_marks
            correct_count += 1
        else:
            mistake_reasons.append(f"{q.topic}: {diag['why_wrong']}")

        if user is not None:
            save_mistake_attempt(
                user["student_id"],
                student_class=student_class,
                board=board,
                subject=q.subject,
                topic=q.topic,
                question_prompt=q.prompt,
                student_answer=selected_answer or "Unanswered",
                student_reasoning="",
                is_correct=diag["is_correct"],
                mistake_category=diag["mistake_category"],
                mistake_tag=diag["mistake_tag"],
                why_wrong=diag["why_wrong"],
                wait_for_learning=False,
            )
            prog = record_misconception_progress(
                user_id=user["id"],
                subject=q.subject,
                topic=q.topic,
                is_correct=diag["is_correct"],
                mistake_tag=diag["mistake_tag"],
                why_wrong=diag["why_wrong"],
            )
            if prog.get("newly_mastered"):
                mark_misconception_mastered(
                    user["student_id"],
                    subject=q.subject,
                    topic=q.topic,
                    mistake_tag=prog.get("mistake_tag", ""),
                )

        topic_updates.append(
            {
                "subject": q.subject,
                "topic": q.topic,
                "is_correct": diag["is_correct"],
                "mistake_reason": diag["why_wrong"],
            }
        )

        reviewed.append(
            {
                "question_id": q.id,
                "prompt": q.prompt,
                "subject": q.subject,
                "topic": q.topic,
                "marks": q_marks,
                "marks_awarded": q_marks if diag["is_correct"] else 0,
                "selected_answer": selected_answer or "Unanswered",
                "correct_answer": q.correct_answer,
                "is_correct": diag["is_correct"],
                "mistake_category_label": MISTAKE_CATEGORIES.get(diag["mistake_category"], "None"),
                "why_wrong": diag["why_wrong"],
                "solution_steps": q.solution_steps,
            }
        )

    accuracy = round((correct_count / len(reviewed)) * 100, 1) if reviewed else 0.0
    updated_plan: List[Dict[str, Any]] = []
    saved_to_memory = False

    if user is not None and topic_updates:
        updated_plan = update_lesson_plan_from_performance(user["id"], topic_updates)
        record_attempt(
            user_id=user["id"],
            mode=mode,
            subject=subject,
            score=score,
            total_marks=total_marks,
            accuracy=accuracy,
            mistake_summary="; ".join(mistake_reasons[:4]),
        )
        saved_to_memory = True

    return {
        "mode": mode,
        "score": score,
        "total_marks": total_marks,
        "correct_count": correct_count,
        "total_questions": len(reviewed),
        "accuracy": accuracy,
        "saved_to_memory": saved_to_memory,
        "reviewed_questions": reviewed,
        "lesson_plan": updated_plan,
    }
