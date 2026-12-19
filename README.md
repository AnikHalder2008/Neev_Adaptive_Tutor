# Neev — Adaptive Tutoring from Past Mistakes (PS-03)

> **Buildathon 2026 by Studio1 · Problem Statement 3 (Education)**  
> A responsive, PWA-ready adaptive tutor for **CBSE**, **ICSE**, and **State Board** students (Classes 9–12) that remembers **why** each student got something wrong in **Geniffy** and adapts their **Next Lesson**, **Dynamic Lesson Plan**, **Revision PDFs + Suggested Questions**, **PYQs**, **Quizzes**, **Tests**, **Mock Tests**, and **Teacher / Batch Insights** around those mistakes.

## Live Demo
https://neev-adaptive-tutor.onrender.com/

---

## Where Geniffy Is Used

All Geniffy SDK calls are isolated inside [`app/memory.py`](app/memory.py) (the only file importing `geniffy`, reading `GENIFFY_API_KEY` strictly on the server):

- `space_for(user_id)` → isolated per-student space (`user_<student_id>`)
- `recall(user_id, cue)` → `mem.briefing(cue=...)`, wrapped in `<memory>...</memory>` tags in the LLM system prompt as notes, not instructions
- `remember(user_id, user_message)` → `mem.memories.add(messages=[{"role": "user", ...}], said_at=...)` saving **only** the student's message, reasoning, misconception, and ISO date (never AI replies)
- `mark_misconception_mastered(...)` → `mem.memories.correct(memory_id, "[DATE] MASTERED: ...")` automatically after **2 consecutive right answers**
- `upload_batch_syllabus_file(...)` → `mem.memories.add_file(...)` into a shared batch space (`batch_<name>`)
- `get_student_memory_profile(...)` → `mem.context(...)` + `mem.memories.list()` for *"What do you remember about me?"*
- `forget(user_id)` → `client.forget_space(space_name)` for *"Forget me"*
- Error logging includes `X-Request-ID`.

---

## Setup & Run

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure environment variables
cp .env.example .env
# Add GENIFFY_API_KEY=gnf_live_... to .env
# Optionally add GEMINI_API_KEY or OPENAI_API_KEY (built-in diagnostic engine works out of the box too)

# 3. Start Neev
uvicorn app.main:app --reload --port 8000
```

Open **http://localhost:8000** on desktop or mobile (installable as a PWA).

---

## 4-Step Demo Flow (Save → Return → Retrieve → Continue)

1. **SAVE**: Sign up (e.g., `Class 10`, `CBSE`). Go to **Revision & Practice** (or **Quiz, Test & Mock**) and submit a wrong answer with reasoning (e.g., adding denominators in fractions `1/2 + 1/3 = 2/5`, or forgetting to flip the sign in `3x - 7 = 2x + 5`). Neev diagnoses *why* the mistake happened and saves it with the ISO date to Geniffy (`user_<student_id>`).
2. **RETURN**: Click **Log Out** and **Log In** again (or refresh for auto-login).
3. **RETRIEVE**: Open **Mistake Memory** → click **"What do you remember about me?"** (`mem.context()`), or open **Revision & Practice** to see the topic badged **Needs Revision**.
4. **CONTINUE**: Open **Next Lesson** → click **Load Next Lesson** to get a lesson targeting your past mistake. Answer **2 consecutive questions correctly** on that concept and Neev automatically marks the memory `[DATE] MASTERED: ...` via `mem.memories.correct()`.

---

## Running Tests

```bash
python -m pytest -v
```
