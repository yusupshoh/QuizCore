import json
import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = "test_tizimi_maxfiy_kalit_2025"

DATA_FILE = os.path.join(os.path.dirname(__file__), "data", "tests.json")


# ── YORDAMCHI FUNKSIYALAR ────────────────────────────────────

def load_data():
    if not os.path.exists(DATA_FILE):
        return {"settings": {"time_limit": 30}, "tests": []}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
            if "settings" not in data:
                data["settings"] = {"time_limit": 30}
            return data
        except json.JSONDecodeError:
            return {"settings": {"time_limit": 30}, "tests": []}


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def get_next_id(tests_list):
    if not tests_list:
        return 1
    return max(t["id"] for t in tests_list) + 1


# ── MARSHRUTLAR ──────────────────────────────────────────────

@app.route("/")
def index():
    data = load_data()
    tests = sorted(data.get("tests", []), key=lambda t: t["id"], reverse=True)
    return render_template("index.html", tests=tests, settings=data["settings"])


@app.route("/create", methods=["GET", "POST"])
def create_test():
    if request.method == "POST":
        title       = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        category    = request.form.get("category", "Umumiy").strip()

        if not title:
            flash("❌ Test nomi bo'sh bo'lishi mumkin emas!", "error")
            return redirect(url_for("create_test"))

        questions = []
        question_index = 1

        while True:
            q_text = request.form.get(f"question_{question_index}", "").strip()
            if not q_text:
                break

            option_count = int(request.form.get(f"option_count_{question_index}", 4))
            option_count = max(2, min(option_count, 8))

            options = []
            for opt_i in range(option_count):
                opt = request.form.get(f"option_{question_index}_{opt_i}", "").strip()
                options.append(opt if opt else f"Variant {opt_i + 1}")

            correct_index = int(request.form.get(f"correct_{question_index}", 0))
            correct_index = max(0, min(correct_index, option_count - 1))

            explanation = request.form.get(f"explanation_{question_index}", "").strip()

            questions.append({
                "id":            question_index,
                "question":      q_text,
                "options":       options,
                "correct_index": correct_index,
                "explanation":   explanation
            })
            question_index += 1

        if not questions:
            flash("❌ Kamida 1 ta savol kiritishingiz kerak!", "error")
            return redirect(url_for("create_test"))

        data = load_data()
        new_test = {
            "id":          get_next_id(data["tests"]),
            "title":       title,
            "description": description,
            "category":    category,
            "created_at":  datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
            "questions":   questions
        }

        data["tests"].append(new_test)
        save_data(data)

        flash(f"✅ '{title}' testi muvaffaqiyatli yaratildi!", "success")
        return redirect(url_for("index"))

    return render_template("create_test.html")


@app.route("/test/<int:test_id>")
def test_detail(test_id):
    data = load_data()
    test = next((t for t in data["tests"] if t["id"] == test_id), None)
    if test is None:
        flash("❌ Test topilmadi!", "error")
        return redirect(url_for("index"))
    # BUG TUZATILDI: settings ham yuborildi
    return render_template("test_detail.html", test=test, settings=data["settings"])


@app.route("/test/<int:test_id>/solve")
def test_solve(test_id):
    data = load_data()
    test = next((t for t in data["tests"] if t["id"] == test_id), None)
    if test is None:
        flash("❌ Test topilmadi!", "error")
        return redirect(url_for("index"))
    return render_template("test_solve.html", test=test, settings=data["settings"])


@app.route("/test/<int:test_id>/result", methods=["POST"])
def test_result(test_id):
    data = load_data()
    test = next((t for t in data["tests"] if t["id"] == test_id), None)
    if test is None:
        flash("❌ Test topilmadi!", "error")
        return redirect(url_for("index"))

    score = 0
    user_answers = {}
    for q in test["questions"]:
        key = f"answer_{q['id']}"
        val = request.form.get(key, "")
        user_answers[str(q["id"])] = int(val) if val.isdigit() else -1
        if user_answers[str(q["id"])] == q["correct_index"]:
            score += 1

    total = len(test["questions"])
    return render_template(
        "test_result.html",
        test=test,
        settings=data["settings"],
        score=score,
        total=total,
        user_answers=user_answers
    )


@app.route("/delete/<int:test_id>", methods=["POST"])
def delete_test(test_id):
    data = load_data()
    before = len(data["tests"])
    data["tests"] = [t for t in data["tests"] if t["id"] != test_id]
    if len(data["tests"]) < before:
        save_data(data)
        flash("🗑️ Test o'chirildi.", "success")
    else:
        flash("❌ Test topilmadi!", "error")
    return redirect(url_for("index"))


# ── SOZLAMALAR ───────────────────────────────────────────────

@app.route("/settings", methods=["GET", "POST"])
def settings():
    data = load_data()

    if request.method == "POST":
        time_limit = request.form.get("time_limit", "30").strip()
        if not time_limit.isdigit() or int(time_limit) < 1:
            flash("❌ Vaqt musbat son bo'lishi kerak!", "error")
            return redirect(url_for("settings"))

        data["settings"]["time_limit"] = int(time_limit)
        save_data(data)
        flash("✅ Sozlamalar saqlandi!", "success")
        return redirect(url_for("settings"))

    return render_template("settings.html", settings=data["settings"])


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)