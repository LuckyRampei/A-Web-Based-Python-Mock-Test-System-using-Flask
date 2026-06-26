"""
Flask Online MCQ Mock Test Platform
------------------------------------
Guest-mode quiz engine styled after the GyanXp real-exam-interface:
top exam header (exam name / candidate / login id), an info bar
(QN / total marks / total time / remaining time / mark), a Question Status
panel, a "Choose Question" navigator grid, and a result screen with review.

Question banks live in data/test1.json ... data/test4.json.
See data/test1.json for the exact schema to follow when you drop in your
own 100 questions per test.
"""

import json
import math
import uuid
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, render_template, request, redirect, url_for, session, abort

app = Flask(__name__)
app.secret_key = "dev-secret-key-change-this-in-production"  # see README for prod notes

DATA_DIR = Path(__file__).parent / "data"
TEST_IDS = [1, 2, 3, 4]


# ---------- Data loading ----------

def load_test(test_id: int) -> dict:
    """Load a mock test's questions + meta from its JSON file."""
    path = DATA_DIR / f"test{test_id}.json"
    if not path.exists():
        abort(404, description=f"Mock test {test_id} not found.")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def test_summary(test_id: int) -> dict:
    data = load_test(test_id)
    total_q = len(data["questions"])
    mpq = data.get("marks_per_question", 1)
    return {
        "id": test_id,
        "title": data.get("title", f"Python Mock Test {test_id}"),
        "time_minutes": data.get("time_minutes", 90),
        "total_questions": total_q,
        "marks_per_question": mpq,
        "total_marks": total_q * mpq,
    }


# ---------- Helpers ----------

def get_session_key(test_id):
    return f"quiz_{test_id}"


def build_review(questions, answers):
    """Rebuild the per-question review from the question bank + session answers.

    Kept out of the session on purpose: with 100 questions the full review
    (question text + options) would blow past the ~4KB signed-cookie limit.
    The session only stores the tiny `answers` map; the review is recomputed
    here whenever it's needed (scoring at submit, rendering at result).
    """
    review = []
    correct = 0
    for q in questions:
        given = answers.get(str(q["id"]))
        is_correct = given is not None and given == q["answer"]
        if is_correct:
            correct += 1
        review.append({
            "question": q["question"],
            "options": q["options"],
            "given": given,
            "correct_index": q["answer"],
            "is_correct": is_correct,
            "attempted": given is not None,
        })
    return review, correct


def grade_for_percentage(pct: float) -> str:
    if pct >= 90:
        return "S"
    elif pct >= 75:
        return "A"
    elif pct >= 60:
        return "B"
    elif pct >= 40:
        return "C"
    return "F"


# ---------- Routes ----------

@app.route("/")
def home():
    tests = [test_summary(tid) for tid in TEST_IDS]
    return render_template("home.html", tests=tests)


@app.route("/test/<int:test_id>/instructions", methods=["GET"])
def instructions(test_id):
    summary = test_summary(test_id)
    return render_template("instructions.html", test=summary)


@app.route("/test/<int:test_id>/start", methods=["POST"])
def start_test(test_id):
    name = request.form.get("name", "").strip() or "Guest User"
    data = load_test(test_id)

    session[get_session_key(test_id)] = {
        "name": name,
        "login_id": uuid.uuid4().hex[:8].upper(),  # mimics GyanXp's Login ID
        "started_at": datetime.now(timezone.utc).isoformat(),
        "time_minutes": data.get("time_minutes", 90),
        "answers": {},  # {question_id(str): selected_option_index}
        "current_index": 0,
        "submitted": False,
    }
    return redirect(url_for("exam", test_id=test_id))


@app.route("/test/<int:test_id>/exam", methods=["GET"])
def exam(test_id):
    key = get_session_key(test_id)
    if key not in session:
        return redirect(url_for("instructions", test_id=test_id))

    state = session[key]
    if state.get("submitted"):
        return redirect(url_for("result", test_id=test_id))

    data = load_test(test_id)
    questions = data["questions"]
    mpq = data.get("marks_per_question", 1)

    q_index = request.args.get("q", state.get("current_index", 0), type=int)
    q_index = max(0, min(q_index, len(questions) - 1))
    state["current_index"] = q_index
    session[key] = state

    current_q = questions[q_index]

    nav_status = []
    for i, q in enumerate(questions):
        qid = str(q["id"])
        status = "attempted" if qid in state["answers"] else "not-attempted"
        if i == q_index:
            status += " current"
        nav_status.append({"index": i, "label": i + 1, "status": status})

    selected = state["answers"].get(str(current_q["id"]))
    attempted_count = len(state["answers"])
    not_attempted_count = len(questions) - attempted_count

    started_at = datetime.fromisoformat(state["started_at"])
    elapsed_seconds = (datetime.now(timezone.utc) - started_at).total_seconds()
    total_seconds = state["time_minutes"] * 60
    remaining_seconds = max(0, math.floor(total_seconds - elapsed_seconds))

    return render_template(
        "exam.html",
        test_id=test_id,
        title=data.get("title"),
        name=state["name"],
        login_id=state["login_id"],
        q_index=q_index,
        total_questions=len(questions),
        current_q=current_q,
        selected=selected,
        nav_status=nav_status,
        attempted_count=attempted_count,
        not_attempted_count=not_attempted_count,
        remaining_seconds=remaining_seconds,
        marks_per_question=mpq,
        total_marks=len(questions) * mpq,
        time_minutes=state["time_minutes"],
    )


@app.route("/test/<int:test_id>/answer", methods=["POST"])
def save_answer(test_id):
    key = get_session_key(test_id)
    if key not in session:
        abort(400)

    state = session[key]
    q_id = request.form.get("question_id")
    option = request.form.get("option")
    action = request.form.get("action", "save_next")  # save_next | save_stay | prev | clear | goto:<index>

    if action == "clear":
        state["answers"].pop(q_id, None)
    elif option is not None and option != "":
        state["answers"][q_id] = int(option)

    data = load_test(test_id)
    total = len(data["questions"])
    current = state["current_index"]

    if action == "save_next":
        target = min(current + 1, total - 1)
    elif action == "prev":
        target = max(current - 1, 0)
    elif action.startswith("goto:"):
        target = max(0, min(int(action.split(":", 1)[1]), total - 1))
    else:  # save_stay / clear / unknown -> stay on current question
        target = current

    session[key] = state
    return redirect(url_for("exam", test_id=test_id, q=target))


@app.route("/test/<int:test_id>/submit", methods=["POST"])
def submit_test(test_id):
    key = get_session_key(test_id)
    if key not in session:
        abort(400)

    state = session[key]
    data = load_test(test_id)
    questions = data["questions"]
    marks_per_question = data.get("marks_per_question", 1)

    review, correct = build_review(questions, state["answers"])

    total = len(questions)
    wrong = sum(1 for r in review if r["attempted"] and not r["is_correct"])
    skipped = total - len(state["answers"])
    score = correct * marks_per_question
    max_score = total * marks_per_question
    percentage = round((correct / total) * 100, 2) if total else 0

    started_at = datetime.fromisoformat(state["started_at"])
    time_taken_seconds = int((datetime.now(timezone.utc) - started_at).total_seconds())
    time_taken_seconds = min(time_taken_seconds, state["time_minutes"] * 60)

    state["submitted"] = True
    state["result"] = {
        "name": state["name"],
        "login_id": state["login_id"],
        "title": data.get("title"),
        "correct": correct,
        "wrong": wrong,
        "skipped": skipped,
        "total": total,
        "attempted": len(state["answers"]),
        "score": score,
        "max_score": max_score,
        "percentage": percentage,
        "grade": grade_for_percentage(percentage),
        "time_taken_seconds": time_taken_seconds,
        # NOTE: `review` is intentionally NOT stored here — it's rebuilt in
        # result() from the JSON bank + session answers to keep the cookie small.
    }
    session[key] = state

    return redirect(url_for("result", test_id=test_id))


@app.route("/test/<int:test_id>/result", methods=["GET"])
def result(test_id):
    key = get_session_key(test_id)
    if key not in session or not session[key].get("submitted"):
        return redirect(url_for("instructions", test_id=test_id))

    state = session[key]
    res = dict(state["result"])  # copy: don't mutate the stored session result
    mins, secs = divmod(res["time_taken_seconds"], 60)
    res["time_taken_display"] = f"{mins:02d}:{secs:02d}"

    # Rebuild the review fresh (kept out of the cookie — see build_review()).
    questions = load_test(test_id)["questions"]
    res["review"], _ = build_review(questions, state["answers"])

    return render_template("result.html", test_id=test_id, res=res)


@app.route("/test/<int:test_id>/retake", methods=["POST"])
def retake(test_id):
    session.pop(get_session_key(test_id), None)
    return redirect(url_for("instructions", test_id=test_id))


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
