<p align="center">
  <img src="https://www.buildathon.studio1hq.com/brand-kit/readme-banner.jpg" alt="Buildathon 2026 by Studio1" width="100%" />
</p>

<h1 align="center">Neev</h1>

<p align="center">An adaptive AI tutor for CBSE, ICSE, and State Board students (Classes 9–12) that remembers <em>why</em> each student got a question wrong and plans the next lesson around it.</p>

<p align="center">
  <img src="https://img.shields.io/badge/Buildathon-2026-2f8cff?style=flat-square" alt="Buildathon 2026" />
  <img src="https://img.shields.io/badge/Problem%20statement-PS--03-f26a1b?style=flat-square" alt="Problem statement" />
  <img src="https://img.shields.io/badge/Memory-Geniffy-17b26a?style=flat-square" alt="Built with Geniffy" />
</p>

<p align="center">
  <a href="#demo">Demo</a> ·
  <a href="#the-problem">Problem</a> ·
  <a href="#how-geniffy-is-used">Geniffy</a> ·
  <a href="#run-it-locally">Run it</a> ·
  <a href="#team">Team</a>
</p>

---

## Demo

| | |
| --- | --- |
| Video (3 minutes) | [Video](https://drive.google.com/file/d/1VYQD1BhDtL4ji9N2EeXchUXjEr36yYWd/view?usp=drive_link) |
| Live app | https://neev-adaptive-tutor.onrender.com/ |
| Slides (PDF) | [docs/slides.pdf](https://docs.google.com/presentation/d/1q7huvENy7m2GT7dKhS6lKeI2TOaFUpY2/edit?usp=drive_link&ouid=112979445376475052509&rtpof=true&sd=true) |
| Problem statement | PS-03 · Adaptive Tutoring from Past Mistakes ([all statements](https://www.buildathon.studio1hq.com/problem-statements)) |

## The problem

Students across Bengal and India repeat the same conceptual and calculation mistakes for months—like flipping signs during transposition, forgetting Kelvin conversions in gas laws, or confusing series vs. parallel resistance—because no app or tutor remembers *why* they got it wrong. Generic quizzes only track scores and reset every session instead of fixing root causes.

## What we built

**Neev** is a responsive, PWA-ready adaptive tutor with full **English / Bengali (`বাংলা`)** support and Light/Dark liquid-glass UI. Students can:

1. **Solve doubts instantly** in the full-height **Doubt Solver** (ephemeral chat with Gemini Vision OCR for uploaded question photos, zero cross-session pollution).
2. **Learn from past mistakes** via **Next Lesson** (typed or handwritten-only photo answer check), **Dynamic Lesson Plan**, and **Revision & Practice** (topic PDFs via `fpdf2` grouped with Suggested Questions and **Needs Revision** badges).
3. **Prepare for boards** with Class 10 & 12 **PYQs**, **Quiz / Test / Mock Test** modes (board-specific mark tiers, e.g., CBSE up to 5 marks vs. ICSE excluding 5 marks, difficulty-scaled sticky timers), **Mistake Memory** (**Mistake Habits** accordion + **Small Mistakes**), and a **Teacher / Batch View**.

## How Geniffy is used

| Step | What happens | Code |
| --- | --- | --- |
| Save | Stores only the student's attempt, reasoning, misconception category/pattern (`[HABIT]` when repeated), and ISO date—never AI replies as facts. Shared batch syllabus notes use `memories.add_file()`. | [app/memory.py](app/memory.py) |
| Return | Signed-in students return automatically via persistent session tokens or log in across devices with email + password (Guest Mode shows a deletion notice and writes nothing to Geniffy). | [app/auth.py](app/auth.py), [app/db.py](app/db.py) |
| Retrieve | Calls `mem.briefing(cue=...)` before every diagnosis and lesson plan (wrapped in `<memory>...</memory>` tags as notes, not instructions), plus `mem.context()`, `mem.search()`, and `mem.memories.list()` for the **Mistake Memory** tab. | [app/memory.py](app/memory.py), [app/tutor.py](app/tutor.py) |
| Continue | Prioritizes weak topics in **Dynamic Lesson Plan**, flags **Needs Revision** on **Revision & Practice** PDFs, groups repeated errors into **Mistake Habits**, and auto-marks misconceptions `[DATE] MASTERED: ...` via `mem.memories.correct()` after **2 consecutive right answers**. | [app/memory.py](app/memory.py), [app/tutor.py](app/tutor.py), [app/assessments.py](app/assessments.py) |

- **Spaces:** Strictly one isolated space per signed-in student (`user_<student_id>`) and one shared space per teacher batch (`batch_<name>`).
- **Data:** Test or consented data only; each student's memory is kept separate; **Mark Mastered / Correct** (`memories.correct()`) and **Forget me** (`client.forget_space()`) are supported; `X-Request-ID` is logged on Geniffy errors.

## Impact

- **Eliminates repeated mistakes:** Turns one-off error logs into grouped **Mistake Habits** with actionable rules to reduce them, retiring a habit only after 2 consecutive correct answers.
- **Saves revision time:** Students jump straight to **Needs Revision** topic PDFs and targeted drills instead of re-reading entire chapters.
- **Supports teachers & regional learners:** Aggregates common misconceptions across a batch (by reason and topic, not just scores) with instant **English / Bengali (`বাংলা`)** switching.

## How it works

```text
Browser / PWA (static/index.html + app.js + styles.css + translations.js)
        │
        ▼  REST / multipart/form-data
FastAPI Backend (app/main.py)
  ├── Auth & Sessions (app/auth.py, app/db.py — SQLite)
  ├── Curriculum, Board Rules & PYQs (app/curriculum.py, app/assessments.py)
  ├── Revision PDF Generator (app/pdf_gen.py — fpdf2)
  ├── Adaptive Tutor & Vision OCR (app/tutor.py — Gemini 3.5 Flash-Lite)
  └── Memory Service (app/memory.py — SOLE file importing geniffy)
        │
        ▼
Geniffy Cloud Memory (user_<student_id> & batch_<name>)
```

- All Geniffy SDK calls live exclusively in [app/memory.py](app/memory.py); `GENIFFY_API_KEY` and `GEMINI_API_KEY` are read strictly on the server from `.env`.
- Doubt Solver chat is strictly ephemeral (client/session only) and wiped on **Log Out** or **Clear Chat**.

## Project structure

```text
.
├── README.md              # this file
├── .env.example           # every key the app needs, no values
├── .gitignore             # excludes .env, *.db, __pycache__, .pytest_cache
├── requirements.txt       # Python dependencies
├── app/
│   ├── memory.py          # the ONLY file that imports and talks to Geniffy
│   ├── main.py            # FastAPI routes (auth, doubt solver, lessons, PDFs, tests, teacher)
│   ├── tutor.py           # adaptive tutor, Gemini Vision OCR, handwritten-only gate
│   ├── assessments.py     # Quiz, exact-mark Test, Mock Test generator & grader
│   ├── curriculum.py      # CBSE/ICSE/State Board rules, Class 10/12 PYQs, diagnostics
│   ├── pdf_gen.py         # fpdf2 revision sheet generator
│   ├── auth.py            # PBKDF2 password hashing & bearer session tokens
│   ├── db.py              # SQLite schema (users, sessions, lesson plan, mastery streaks)
│   └── config.py          # server-side env loader
├── static/
│   ├── index.html         # responsive desktop sidebar + mobile bottom-nav PWA shell
│   ├── styles.css         # dual-mode Light/Dark liquid-glass theme & animations
│   ├── app.js             # UI logic, Doubt Solver, Mistake Habits accordion, assessments
│   ├── translations.js    # centralized English / Bengali (বাংলা) i18n dictionary
│   ├── manifest.json      # PWA manifest
│   ├── sw.js              # service worker
│   └── icon.svg           # app icon
└── tests/
    └── test_app.py        # auth, board rules, PDFs, handwriting gate, habits & live Geniffy tests
```

## Run it locally

```bash
git clone https://github.com/AnikHalder2008/Neev_Adaptive_Tutor.git
cd Neev_Adaptive_Tutor
cp .env.example .env    # add GENIFFY_API_KEY (and optional GEMINI_API_KEY)
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

Open **http://localhost:8000** in your browser. Run tests with:

```bash
python -m pytest -v
```

Never commit `.env`. Keep `GENIFFY_API_KEY` in server code only.

## Tech stack

| Layer | Choice |
| --- | --- |
| Frontend | HTML5, CSS3 (Liquid Glass + dual-mode Light/Dark theme), Vanilla JS, PWA (`manifest.json` + `sw.js`), EN/BN i18n (`Noto Sans Bengali`) |
| Backend | Python 3.11, FastAPI, Uvicorn, SQLite, `fpdf2` (Revision PDFs) |
| AI model | Google Gemini (`gemini-3.5-flash-lite` for Vision OCR, Doubt Solver & adaptive explanations) + built-in deterministic diagnostic engine |
| Memory | Geniffy (`geniffy` Python SDK) |

## Team

| Name | Role | GitHub |
| --- | --- | --- |
| Anik Halder | Creator / Developer | [@AnikHalder2008](https://github.com/AnikHalder2008) |
| Anik Banerjee | Helper / Developer | [@anikbanerjee1122-ops](https://github.com/anikbanerjee1122-ops) |

## Submission checklist

- [x] The demo shows save, return, retrieve and continue
- [x] Geniffy is used in the core flow, with links to the files above
- [x] The 3-minute video and the slides (PDF) are linked
- [x] `.env.example` is included and no keys are committed
- [ ] The developer feedback form is submitted

---

<p align="center">Built at <a href="https://www.buildathon.studio1hq.com">Buildathon 2026</a> by Studio1 · Memory by <a href="https://geniffy.com">Geniffy</a></p>
