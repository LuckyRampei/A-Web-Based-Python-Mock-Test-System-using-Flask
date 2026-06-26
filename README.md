# A Web-Based Python Mock Test System (NIELIT O-Level)

A Flask-based online MCQ mock-test platform for practising the **NIELIT O-Level
Python** syllabus. It recreates a real computer-based-test (CBT) exam-hall
experience: a live countdown timer, a question navigator with attempted/skipped
tracking, automatic scoring, grading, and a full per-question answer review.

Guest mode — **no login, no database.** One in-progress attempt lives in a signed
browser cookie, so it's simple to run and deploy.

---

## Tests & difficulty tiers

Four full-length tests of **100 questions** each, graded from easiest to hardest:

| Test | Tier | Focus |
|------|------|-------|
| 1 | **Foundation** | Syntax, variables, operators, data types, basic control flow, intro to data structures and NumPy/Pandas |
| 2 | **Intermediate** | Methods, type conversion, functions/lambdas, files & modules, NumPy/Pandas basics |
| 3 | **Advanced** | Comprehensions, scope, recursion, `*args`/`**kwargs`, search/sort algorithms, NumPy indexing, Pandas selection |
| 4 | **Mastery** | Edge-case output prediction, vectorised NumPy (axis ops, broadcasting), Pandas `groupby`/`apply`/`merge` |

All questions stay strictly within the NIELIT O-Level objectives:
Python basics · flowcharts & algorithms · control structures ·
lists/strings/tuples/sets/dicts · built-in & user-defined functions ·
files & modules/packages · NumPy arrays & elementary Pandas data handling.

---

## Run it

```bash
pip install -r requirements.txt
python app.py
```

Then visit **http://localhost:5000**

Requires Python 3 and Flask (the only dependency). The mock-test questions are
plain text, so NumPy/Pandas are **not** needed to run the app.

---

## How it works (quick map)

- `app.py` — all routes, scoring, and timer logic; Flask `session` holds the
  per-guest attempt (no DB).
- `data/test1–4.json` — the four question banks (source of truth).
- `templates/` — Jinja2 pages: `home`, `instructions`, `exam`, `result`.
- `static/css/style.css` — styling (design tokens at the top under `:root`).
- `static/js/exam.js` — countdown timer + navigation wiring.

The **timer is computed server-side** from the attempt's start time, so refreshing
the page can't reset the clock; when it hits zero the exam auto-submits. The
per-question **review is rebuilt on the result page** from the question bank +
the small answers map, keeping the session cookie well under the browser limit.

---

## Adding or replacing questions

Edit `data/test1.json` … `data/test4.json`. Each file follows this shape:

```json
{
  "title": "Python Mock Test 1 (Foundation)",
  "time_minutes": 90,
  "marks_per_question": 1,
  "questions": [
    {
      "id": 1,
      "question": "What is the output of print(2 + 3 * 4)?",
      "options": ["20", "14", "24", "Error"],
      "answer": 1
    }
  ]
}
```

- `id` — unique integer per question within the file.
- `options` — list of 4 strings (labelled A/B/C/D in the UI).
- `answer` — **0-based** index of the correct option (0=A, 1=B, 2=C, 3=D).
- `time_minutes` — total time for the whole test.
- `marks_per_question` — applied uniformly.

Paste your questions in following this shape and everything else (scoring,
timer, navigator, review) works automatically.

---

## Notes

- State is stored in a **signed cookie**, scoped per browser — closing the tab
  loses an in-progress attempt by design (guest mode).
- Change `app.secret_key` in `app.py` and set `debug=False` before deploying
  anywhere public.

---

## Tech stack

Python 3 · Flask · Jinja2 · vanilla JavaScript · plain CSS. No build step,
no frontend framework, no ORM.
