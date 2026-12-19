"""Geniffy memory service layer for Neev (PS-03).

This module is the ONLY file in Neev that imports `geniffy`.
Follows Buildathon Path 1 & PS-03 rules:
1. One shared Geniffy client per process, initialized from GENIFFY_API_KEY.
2. Strictly one isolated space per signed-in student: space_for(user_id) -> user_<id>.
3. Exposes space_for(user_id), recall(user_id, cue), remember(user_id, user_message), forget(user_id).
4. Logs X-Request-ID on Geniffy errors.
5. Saves only the student's message, reasoning, misconception, and ISO date (never AI replies).
6. Auto-mastery via mem.memories.correct(memory_id, "[DATE] MASTERED: ...") after 2 consecutive right answers.
7. Shared batch space helper using memories.add_file() into batch_<name>.
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timezone
from typing import Any, BinaryIO, Dict, List, Optional, Union

from geniffy import Geniffy, GeniffyError

from app.config import get_settings

logger = logging.getLogger("neev.memory")

_client: Optional[Geniffy] = None


class MemoryNotConfiguredError(RuntimeError):
    """Raised when GENIFFY_API_KEY is not configured."""


class MemoryServiceError(RuntimeError):
    """Raised when a Geniffy API call fails, carrying X-Request-ID."""

    def __init__(self, message: str, request_id: Optional[str] = None):
        super().__init__(message)
        self.request_id = request_id


def sanitize_student_id(student_id: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]", "_", (student_id or "").strip().lower())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    if not cleaned:
        raise ValueError("user_id / student_id must not be empty")
    return cleaned[:48]


def space_for(user_id: str) -> str:
    """Return the isolated Geniffy space name for a student."""
    return f"user_{sanitize_student_id(user_id)}"


# Backward-compatible alias
space_name_for = space_for


def batch_space_for(batch_name: str) -> str:
    """Return the shared Geniffy space name for a teacher/student batch."""
    return f"batch_{sanitize_student_id(batch_name)}"


def get_geniffy_client() -> Geniffy:
    global _client
    settings = get_settings()
    if not settings.geniffy_configured:
        raise MemoryNotConfiguredError(
            "GENIFFY_API_KEY is not set. Add it to .env and restart the server."
        )
    if _client is None:
        _client = Geniffy(api_key=settings.geniffy_api_key)
    return _client


def set_geniffy_client_for_testing(client: Optional[Geniffy]) -> None:
    global _client
    _client = client


def _log_and_raise(action: str, space: str, exc: GeniffyError) -> None:
    request_id = getattr(exc, "request_id", None)
    status_code = getattr(exc, "status_code", None)
    logger.error(
        "Geniffy %s failed for space=%s status=%s X-Request-ID=%s error=%s",
        action,
        space,
        status_code,
        request_id,
        exc,
    )
    raise MemoryServiceError(
        f"Geniffy {action} error (X-Request-ID: {request_id}): {exc}",
        request_id=request_id,
    ) from exc


def recall(
    user_id: str,
    cue: str,
    project: Optional[str] = None,
) -> Dict[str, Any]:
    """Recall fast student briefing from Geniffy before the tutor responds."""
    space_name = space_for(user_id)
    client = get_geniffy_client()
    mem = client.space(space_name)
    try:
        raw_briefing = mem.briefing(
            cue=cue or "past mistakes and learning profile",
            project=project,
        )
        has_memory = bool(raw_briefing and raw_briefing.strip())
        briefing_text = (
            raw_briefing.strip()
            if has_memory
            else "Nothing is known about this student yet."
        )
        return {
            "space": space_name,
            "has_memory": has_memory,
            "briefing": briefing_text,
            "cue": cue,
        }
    except GeniffyError as exc:
        _log_and_raise("briefing", space_name, exc)
        raise  # unreachable


# Backward-compatible alias
recall_briefing = recall


def remember(
    user_id: str,
    user_message: str,
    *,
    title: Optional[str] = None,
    labels: Optional[Dict[str, str]] = None,
    wait_for_learning: bool = False,
) -> Dict[str, Any]:
    """Save only the student's message/attempt with ISO timestamp (never AI replies)."""
    space_name = space_for(user_id)
    client = get_geniffy_client()
    mem = client.space(space_name)
    iso_now = datetime.now(timezone.utc).isoformat()
    stamped_message = f"[{iso_now}] {user_message}"

    try:
        source = mem.memories.add(
            messages=[{"role": "user", "content": stamped_message}],
            title=title,
            said_at=iso_now,
            labels=labels,
        )
        source_id = getattr(source, "id", None)
        learned_status = getattr(source, "status", "processing")

        if wait_for_learning and source_id:
            waited = mem.sources.wait(source_id, timeout=90.0, interval=2.0)
            learned_status = getattr(waited, "status", "ready")

        return {
            "space": space_name,
            "source_id": source_id,
            "status": learned_status,
            "saved_note": stamped_message,
        }
    except GeniffyError as exc:
        _log_and_raise("memories.add", space_name, exc)
        raise  # unreachable


REMEDIATION_HINTS: Dict[str, List[str]] = {
    "sign_flip_transposition": [
        "Use the balance rule: add/subtract the same term on both sides instead of 'moving' it.",
        "Always check your final value by plugging it back into LHS and RHS.",
    ],
    "discriminant_sign_error": [
        "Write a, b, and c with their signs inside parentheses before computing b^2 - 4ac.",
        "Remember: (-b)^2 is always positive, and minus times minus is plus.",
    ],
    "vieta_sign_error": [
        "Double-check the negative sign in Sum = -b/a (especially when b is already negative).",
        "Divide both sum and product by the leading coefficient a.",
    ],
    "missing_negative_root": [
        "Whenever you take a square root to solve k^2 = N, write k = ±√N.",
        "Substitute both positive and negative roots back into the discriminant check.",
    ],
    "acceleration_sign_omission": [
        "Always write final velocity v first: a = (v - u) / t.",
        "If an object is slowing down or stopping, expect a negative acceleration.",
    ],
    "series_parallel_mixup": [
        "In parallel, total resistance is always smaller than the smallest individual resistor.",
        "Circle 1/R_eq on your rough sheet so you remember to invert at the last step.",
    ],
    "celsius_kelvin_omission": [
        "In every gas law, convert °C to Kelvin (K = °C + 273) before writing ratios.",
        "Double-check temperature units in the very first line of your solution.",
    ],
    "since_for_from_confusion": [
        "Use 'since' for a starting point (e.g., 2019, Monday) and 'for' for a duration (e.g., 5 years).",
    ],
    "power_rule_derivative": [
        "For d/dx (x^n), bring the power n down in front AND subtract 1: n·x^(n-1).",
        "For x^2, bring down 2 and reduce 2-1=1 to get 2x (not x).",
    ],
}


def _extract_field(text: str, pattern: str) -> str:
    match = re.search(pattern, text, flags=re.IGNORECASE)
    return match.group(1).strip() if match else ""


def _parse_mistake_entry(item: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Parse a Geniffy memory note into structured mistake info for UI grouping."""
    raw_text = (item.get("text") or "").strip()
    if not raw_text:
        return None

    # Ignore pure correct attempts that are not mistakes or mastered corrections
    is_mastered = "MASTERED:" in raw_text.upper()
    lower = raw_text.lower()
    is_mistake = (
        "got this question wrong" in lower
        or "misconception:" in lower
        or "mistake category:" in lower
        or "why i got it wrong:" in lower
        or "[habit]" in lower
        or is_mastered
    )
    if not is_mistake:
        return None

    # Extract ISO date prefix if present: [2026-12-19T...]
    date_str = _extract_field(raw_text, r"^\[(\d{4}-\d{2}-\d{2})(?:[T\s][^]]*)?\]")
    if not date_str:
        created = str(item.get("created_at") or "")
        date_str = created[:10] if len(created) >= 10 else ""

    # Extract heading/pattern
    explicit_pattern = _extract_field(raw_text, r"Pattern:\s*([^\n|.;]+)")
    tag_match = _extract_field(raw_text, r"Misconception:\s*[^(]+\(([^)]+)\)")
    if not tag_match:
        tag_match = _extract_field(raw_text, r"Mistake category:\s*[^(]+\(([^)]+)\)")

    question = _extract_field(raw_text, r"got this question wrong:\s*'([^']+)'")
    wrong_answer = _extract_field(raw_text, r"My answer was\s*'([^']+)'")
    reasoning = _extract_field(raw_text, r"My reasoning:\s*'([^']+)'")
    why_wrong = _extract_field(raw_text, r"Why I got it wrong:\s*(.+)$")
    heading = explicit_pattern or (tag_match.replace("_", " ") if tag_match else "")
    if heading and "_" in heading and " " not in heading:
        heading = heading.replace("_", " ")
    if not heading:
        # Fallback concise heading from text
        heading = raw_text[:60].strip()

    key = re.sub(r"\s+", " ", (explicit_pattern or tag_match or heading).strip().lower())
    ways_to_reduce = REMEDIATION_HINTS.get(tag_match, [])
    if not ways_to_reduce and why_wrong:
        ways_to_reduce = [
            f"Pause before finalizing your step: watch out for '{why_wrong[:110]}'.",
            "Verify your result by substituting it back or checking units/signs.",
        ]
    elif not ways_to_reduce:
        ways_to_reduce = [
            "Review the core rule before solving and double-check your intermediate step.",
            "Write down every step clearly instead of skipping algebra mentally.",
        ]

    return {
        "memory_id": item.get("id"),
        "key": key,
        "heading": heading,
        "tag": tag_match,
        "question": question or "Practice Question",
        "wrong_answer": wrong_answer,
        "reasoning": "" if reasoning.lower() == "not provided" else reasoning,
        "why_wrong": why_wrong,
        "date": date_str,
        "mastered": is_mastered,
        "is_habit_tagged": "[HABIT]" in raw_text.upper(),
        "ways_to_reduce": ways_to_reduce,
        "text": raw_text,
    }


def _count_existing_pattern(student_id: str, pattern_key: str) -> int:
    """Count existing occurrences of a mistake pattern inside the student's Geniffy space."""
    if not pattern_key:
        return 0
    space_name = space_for(student_id)
    client = get_geniffy_client()
    mem = client.space(space_name)
    try:
        page = mem.memories.list(limit=100)
        raw_items = getattr(page, "items", None)
        if raw_items is None:
            raw_items = getattr(page, "memories", None) or []
        norm = pattern_key.strip().lower()
        count = 0
        for item in raw_items:
            txt = (getattr(item, "text", None) or getattr(item, "content", "")).lower()
            if "mastered:" in txt:
                continue
            if norm in txt:
                count += 1
        return count
    except GeniffyError:
        return 0


def save_mistake_attempt(
    student_id: str,
    *,
    student_class: str,
    board: str,
    subject: str,
    topic: str,
    question_prompt: str,
    student_answer: str,
    student_reasoning: str,
    is_correct: bool,
    mistake_category: str,
    mistake_tag: str,
    why_wrong: str,
    mistake_pattern: str = "",
    wait_for_learning: bool = False,
) -> Dict[str, Any]:
    """Save the student's attempt, reasoning, misconception, and ISO date to Geniffy."""
    pattern_label = (mistake_pattern or mistake_tag or "").strip()
    is_habit = False

    if is_correct:
        student_note = (
            f"[{board} Class {student_class} | {subject} | {topic}] I solved: '{question_prompt}'. "
            f"My answer was '{student_answer}' (Correct). "
            f"My reasoning: '{student_reasoning or 'Not provided'}'."
        )
    else:
        prior_count = _count_existing_pattern(student_id, pattern_label)
        is_habit = prior_count >= 1
        habit_prefix = "[HABIT] " if is_habit else ""
        pattern_part = f" Pattern: {pattern_label}." if pattern_label else ""
        student_note = (
            f"{habit_prefix}[{board} Class {student_class} | {subject} | {topic}] "
            f"I got this question wrong: '{question_prompt}'. "
            f"My answer was '{student_answer}'. "
            f"My reasoning: '{student_reasoning or 'Not provided'}'. "
            f"Misconception: {mistake_category} ({mistake_tag}).{pattern_part} "
            f"Why I got it wrong: {why_wrong}"
        )

    labels = {
        "board": board.lower().replace(" ", "_"),
        "class": str(student_class),
        "subject": subject.lower(),
        "topic": topic.lower().replace(" ", "_"),
        "outcome": "correct" if is_correct else "mistake",
        "mistake_category": mistake_category,
        "mistake_tag": mistake_tag,
    }
    if is_habit:
        labels["habit"] = "true"

    return remember(
        student_id,
        student_note,
        title=f"{'[HABIT] ' if is_habit else ''}{board} Cl{student_class} {subject} - {topic} ({'correct' if is_correct else mistake_tag})",
        labels=labels,
        wait_for_learning=wait_for_learning,
    )


def mark_misconception_mastered(
    user_id: str,
    *,
    subject: str,
    topic: str,
    mistake_tag: str = "",
) -> List[Dict[str, Any]]:
    """Mark matching misconception memories as MASTERED using mem.memories.correct()."""
    space_name = space_for(user_id)
    client = get_geniffy_client()
    mem = client.space(space_name)
    iso_date = datetime.now(timezone.utc).date().isoformat()
    corrected: List[Dict[str, Any]] = []

    try:
        matches = mem.search(topic, limit=10) or []
        if not matches:
            page = mem.memories.list(limit=30)
            matches = getattr(page, "items", None) or getattr(page, "memories", None) or []
        for item in matches:
            mem_id = getattr(item, "id", None)
            text = getattr(item, "text", None) or getattr(item, "content", "")
            if mem_id is None or "MASTERED:" in text:
                continue
            if topic.lower() in text.lower() or (mistake_tag and mistake_tag.lower() in text.lower()):
                new_text = f"[{iso_date}] MASTERED: {subject} - {topic} ({mistake_tag or 'concept'}) — previously: {text}"
                res = mem.memories.correct(int(mem_id), new_text)
                corrected.append({"memory_id": mem_id, "corrected_text": new_text, "result": res})
        return corrected
    except GeniffyError as exc:
        _log_and_raise("memories.correct(mastery)", space_name, exc)
        return []


def upload_batch_syllabus_file(
    batch_name: str,
    file_obj: Union[str, bytes, BinaryIO],
    *,
    filename: str,
    title: Optional[str] = None,
) -> Dict[str, Any]:
    """Upload syllabus/notes once into a shared batch space (`batch_<name>`) via memories.add_file()."""
    space_name = batch_space_for(batch_name)
    client = get_geniffy_client()
    mem = client.space(space_name)
    try:
        source = mem.memories.add_file(
            file_obj,
            filename=filename,
            title=title or filename,
            labels={"batch": sanitize_student_id(batch_name), "kind": "syllabus_note"},
        )
        return {
            "space": space_name,
            "source_id": getattr(source, "id", None),
            "status": getattr(source, "status", "processing"),
            "filename": filename,
        }
    except GeniffyError as exc:
        _log_and_raise("memories.add_file", space_name, exc)
        raise  # unreachable


def get_student_memory_profile(
    student_id: str,
    question: str = "What recurring mistakes has this student made, why did they get them wrong, and what should they practice next?",
) -> Dict[str, Any]:
    space_name = space_for(student_id)
    client = get_geniffy_client()
    mem = client.space(space_name)
    try:
        context_text = mem.context(question, limit=12, with_sources=True)
        page = mem.memories.list(limit=30)
        raw_items = getattr(page, "items", None)
        if raw_items is None:
            raw_items = getattr(page, "memories", None) or []

        memories: List[Dict[str, Any]] = []
        for item in raw_items:
            memories.append(
                {
                    "id": getattr(item, "id", None),
                    "text": getattr(item, "text", None) or getattr(item, "content", ""),
                    "kind": getattr(item, "kind", None),
                    "created_at": str(getattr(item, "created_at", "") or ""),
                }
            )

        return {
            "space": space_name,
            "context": context_text,
            "memories": memories,
        }
    except GeniffyError as exc:
        _log_and_raise("context/list", space_name, exc)
        raise  # unreachable


def get_grouped_mistake_memory(
    student_id: str,
    *,
    habit_threshold: int = 2,
    question: str = "What recurring mistakes has this student made, why did they get them wrong, and what should they practice next?",
) -> Dict[str, Any]:
    """Derive Mistake Habits (repeated >= threshold) and Small Mistakes directly from Geniffy."""
    profile = get_student_memory_profile(student_id, question=question)
    memories = profile["memories"]

    grouped: Dict[str, Dict[str, Any]] = {}
    for mem_item in memories:
        parsed = _parse_mistake_entry(mem_item)
        if not parsed:
            continue
        if parsed["mastered"]:
            # Mastered notes stay in history under small_mistakes with mastered=True
            continue
        key = parsed["key"]
        if key not in grouped:
            grouped[key] = {
                "key": key,
                "heading": parsed["heading"],
                "tag": parsed["tag"],
                "ways_to_reduce": parsed["ways_to_reduce"],
                "mistakes": [],
                "habit_flagged": False,
            }
        grouped[key]["mistakes"].append(
            {
                "memory_id": parsed["memory_id"],
                "question": parsed["question"],
                "wrong_answer": parsed["wrong_answer"],
                "reasoning": parsed["reasoning"],
                "why_wrong": parsed["why_wrong"],
                "date": parsed["date"],
                "text": parsed["text"],
            }
        )
        if parsed["is_habit_tagged"]:
            grouped[key]["habit_flagged"] = True

    mistake_habits: List[Dict[str, Any]] = []
    small_mistakes: List[Dict[str, Any]] = []

    for g in grouped.values():
        count = len(g["mistakes"])
        if count >= habit_threshold or g["habit_flagged"]:
            mistake_habits.append(
                {
                    "heading": g["heading"],
                    "tag": g["tag"],
                    "count": count,
                    "ways_to_reduce": g["ways_to_reduce"],
                    "mistakes": g["mistakes"],
                }
            )
        else:
            for m in g["mistakes"]:
                small_mistakes.append(
                    {
                        "memory_id": m["memory_id"],
                        "heading": g["heading"],
                        "tag": g["tag"],
                        "question": m["question"],
                        "wrong_answer": m["wrong_answer"],
                        "why_wrong": m["why_wrong"],
                        "date": m["date"],
                        "mastered": False,
                        "text": m["text"],
                    }
                )

    mistake_habits.sort(key=lambda h: h["count"], reverse=True)
    return {
        "space": profile["space"],
        "context": profile["context"],
        "habit_threshold": habit_threshold,
        "mistake_habits": mistake_habits,
        "small_mistakes": small_mistakes,
        "memories": memories,
    }


def search_student_memories(student_id: str, query: str, limit: int = 8) -> List[Dict[str, Any]]:
    space_name = space_for(student_id)
    client = get_geniffy_client()
    mem = client.space(space_name)
    try:
        results = mem.search(query, limit=limit)
        return [
            {
                "id": getattr(item, "id", None),
                "text": getattr(item, "text", None) or getattr(item, "content", ""),
                "kind": getattr(item, "kind", None),
            }
            for item in (results or [])
        ]
    except GeniffyError as exc:
        _log_and_raise("search", space_name, exc)
        raise  # unreachable


def correct_student_memory(student_id: str, memory_id: int, corrected_text: str) -> Dict[str, Any]:
    space_name = space_for(student_id)
    client = get_geniffy_client()
    mem = client.space(space_name)
    try:
        res = mem.memories.correct(memory_id, corrected_text)
        return {
            "space": space_name,
            "memory_id": memory_id,
            "corrected_text": corrected_text,
            "result": res,
        }
    except GeniffyError as exc:
        _log_and_raise("memories.correct", space_name, exc)
        raise  # unreachable


def forget(user_id: str) -> Dict[str, Any]:
    """Erase a student's Geniffy space completely."""
    space_name = space_for(user_id)
    client = get_geniffy_client()
    try:
        res = client.forget_space(space_name)
        return {
            "space": space_name,
            "forgotten": True,
            "result": res,
        }
    except GeniffyError as exc:
        _log_and_raise("forget_space", space_name, exc)
        raise  # unreachable


# Backward-compatible alias
forget_student_space = forget
