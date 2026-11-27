"""
app.py
------
Main Flask application for WorkFlow AI v2 - Professional Communication Assistant.

5-Page Wireframe:
  1. /login           - Sign In
  2. /signup          - Create Account
  3. /dashboard       - Executive Dashboard & Action Items Tracker (with CSV export)
  4. /writing-studio  - 6-Mode AI Studio (Email, Smart Reply, Structured Doc, Grammar, Tone, Translator)
  5. /meetings        - Meeting Summary & Automatic Action Items Extractor
"""

import csv
import io
import json
import os
from functools import wraps
from dotenv import load_dotenv
from flask import (
    Flask,
    Response,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from database import get_db_connection, init_db
from gemini_helper import (
    analyze_meeting_notes,
    generate_writing_output,
    is_gemini_configured,
)

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "workflow-ai-v2-dev-secret-change-me")

init_db()


def login_required(view_func):
    """Protects private routes so only signed-in users can access them."""
    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Please sign in to access WorkFlow AI.", "warning")
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)
    return wrapped_view


@app.context_processor
def inject_global_context():
    return {
        "gemini_live": is_gemini_configured(),
        "current_user_name": session.get("user_name"),
    }


@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# Page 1: Login
# ---------------------------------------------------------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db_connection()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["full_name"]
            session["user_email"] = user["email"]
            flash(f"Welcome back, {user['full_name']}.", "success")
            return redirect(url_for("dashboard"))

        flash("Invalid email or password. Please try again.", "error")

    return render_template("login.html")


# ---------------------------------------------------------------------------
# Page 2: Sign Up
# ---------------------------------------------------------------------------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not full_name or not email or not password:
            flash("All fields are required.", "error")
            return render_template("signup.html")

        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "error")
            return render_template("signup.html")

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template("signup.html")

        password_hash = generate_password_hash(password)
        conn = get_db_connection()
        try:
            cursor = conn.execute(
                "INSERT INTO users (full_name, email, password_hash) VALUES (?, ?, ?)",
                (full_name, email, password_hash),
            )
            conn.commit()
            user_id = cursor.lastrowid
        except Exception:
            conn.close()
            flash("An account with this email already exists. Please sign in.", "error")
            return render_template("signup.html")
        conn.close()

        session["user_id"] = user_id
        session["user_name"] = full_name
        session["user_email"] = email
        flash("Account created! Welcome to WorkFlow AI.", "success")
        return redirect(url_for("dashboard"))

    return render_template("signup.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# Page 3: Executive Dashboard & Action Items Tracker
# ---------------------------------------------------------------------------
@app.route("/dashboard")
@login_required
def dashboard():
    user_id = session["user_id"]
    conn = get_db_connection()

    action_items = conn.execute(
        """
        SELECT * FROM action_items
        WHERE user_id = ?
        ORDER BY is_completed ASC, created_at DESC
        """,
        (user_id,),
    ).fetchall()

    doc_count = conn.execute(
        "SELECT COUNT(*) FROM documents WHERE user_id = ?", (user_id,)
    ).fetchone()[0]

    meeting_count = conn.execute(
        "SELECT COUNT(*) FROM meetings WHERE user_id = ?", (user_id,)
    ).fetchone()[0]
    conn.close()

    total_items = len(action_items)
    completed_items = sum(1 for item in action_items if item["is_completed"] == 1)
    pending_items = total_items - completed_items
    completion_pct = round((completed_items / total_items) * 100) if total_items else 0

    stats = {
        "total_items": total_items,
        "completed_items": completed_items,
        "pending_items": pending_items,
        "completion_pct": completion_pct,
        "doc_count": doc_count,
        "meeting_count": meeting_count,
    }
    return render_template("dashboard.html", action_items=action_items, stats=stats)


@app.route("/action-items/add", methods=["POST"])
@login_required
def add_action_item():
    task = request.form.get("task", "").strip()
    owner = request.form.get("owner", "Me").strip() or "Me"
    priority = request.form.get("priority", "Medium").strip()
    due_date = request.form.get("due_date", "").strip()

    if not task:
        flash("Action item cannot be empty.", "error")
        return redirect(url_for("dashboard"))

    conn = get_db_connection()
    conn.execute(
        """
        INSERT INTO action_items (user_id, task, owner, priority, due_date, source_meeting)
        VALUES (?, ?, ?, ?, ?, 'Manual')
        """,
        (session["user_id"], task, owner, priority, due_date),
    )
    conn.commit()
    conn.close()
    flash("Action item added.", "success")
    return redirect(url_for("dashboard"))


@app.route("/action-items/toggle/<int:item_id>", methods=["POST"])
@login_required
def toggle_action_item(item_id):
    conn = get_db_connection()
    item = conn.execute(
        "SELECT is_completed FROM action_items WHERE id = ? AND user_id = ?",
        (item_id, session["user_id"]),
    ).fetchone()
    if item:
        conn.execute(
            "UPDATE action_items SET is_completed = ? WHERE id = ? AND user_id = ?",
            (0 if item["is_completed"] == 1 else 1, item_id, session["user_id"]),
        )
        conn.commit()
    conn.close()
    return redirect(url_for("dashboard"))


@app.route("/action-items/delete/<int:item_id>", methods=["POST"])
@login_required
def delete_action_item(item_id):
    conn = get_db_connection()
    conn.execute(
        "DELETE FROM action_items WHERE id = ? AND user_id = ?",
        (item_id, session["user_id"]),
    )
    conn.commit()
    conn.close()
    flash("Action item removed.", "info")
    return redirect(url_for("dashboard"))


@app.route("/action-items/export")
@login_required
def export_action_items_csv():
    conn = get_db_connection()
    rows = conn.execute(
        """
        SELECT task, owner, priority, due_date, source_meeting, is_completed, created_at
        FROM action_items
        WHERE user_id = ?
        ORDER BY is_completed ASC, created_at DESC
        """,
        (session["user_id"],),
    ).fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Action Item", "Owner", "Priority", "Due Date", "Source", "Status", "Created At"])
    for r in rows:
        writer.writerow([
            r["task"], r["owner"], r["priority"], r["due_date"],
            r["source_meeting"], "Completed" if r["is_completed"] == 1 else "Pending", r["created_at"],
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=workflow_action_items.csv"},
    )


# ---------------------------------------------------------------------------
# Page 4: 6-Mode Writing & Email Studio
# ---------------------------------------------------------------------------
@app.route("/writing-studio")
@login_required
def writing_studio():
    conn = get_db_connection()
    documents = conn.execute(
        "SELECT * FROM documents WHERE user_id = ? ORDER BY created_at DESC",
        (session["user_id"],),
    ).fetchall()
    conn.close()
    return render_template("writing_studio.html", documents=documents)


@app.route("/api/writing/generate", methods=["POST"])
@login_required
def api_generate_writing():
    data = request.get_json(silent=True) or {}
    mode = data.get("mode", "email").strip().lower()
    title = data.get("title", "").strip()
    input_text = data.get("input_text", "").strip()
    tone = data.get("tone", "Formal").strip() or "Formal"
    extra_context = data.get("extra_context", "").strip()
    target_language = data.get("target_language", "Hindi").strip() or "Hindi"

    if mode not in {"email", "reply", "document", "grammar", "tone", "translate"}:
        return jsonify({"error": "Invalid writing mode selected."}), 400

    if not input_text:
        return jsonify({"error": "Please enter or dictate your text first."}), 400

    final_title = title or f"{mode.capitalize()} Draft"
    output_text, used_live_ai = generate_writing_output(
        mode=mode,
        title=final_title,
        input_text=input_text,
        tone=tone,
        extra_context=extra_context,
        target_language=target_language,
    )

    conn = get_db_connection()
    cursor = conn.execute(
        """
        INSERT INTO documents (user_id, doc_type, title, tone, input_text, output_text)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (session["user_id"], mode, final_title, tone, input_text, output_text),
    )
    conn.commit()
    doc_id = cursor.lastrowid
    conn.close()

    return jsonify({
        "id": doc_id,
        "mode": mode,
        "title": final_title,
        "tone": tone,
        "input_text": input_text,
        "output": output_text,
        "used_live_ai": used_live_ai,
    })


@app.route("/writing-studio/delete/<int:doc_id>", methods=["POST"])
@login_required
def delete_document(doc_id):
    conn = get_db_connection()
    conn.execute("DELETE FROM documents WHERE id = ? AND user_id = ?", (doc_id, session["user_id"]))
    conn.commit()
    conn.close()
    flash("Saved document deleted.", "info")
    return redirect(url_for("writing_studio"))


# ---------------------------------------------------------------------------
# Page 5: Meeting Intelligence Hub
# ---------------------------------------------------------------------------
@app.route("/meetings")
@login_required
def meetings():
    conn = get_db_connection()
    raw_meetings = conn.execute(
        "SELECT * FROM meetings WHERE user_id = ? ORDER BY created_at DESC",
        (session["user_id"],),
    ).fetchall()
    conn.close()

    meeting_list = []
    for m in raw_meetings:
        try:
            items = json.loads(m["action_items_json"] or "[]")
        except Exception:
            items = []
        meeting_list.append({
            "id": m["id"],
            "title": m["title"],
            "meeting_date": m["meeting_date"],
            "summary_output": m["summary_output"],
            "action_items": items,
            "created_at": m["created_at"],
        })
    return render_template("meetings.html", meetings=meeting_list)


@app.route("/api/meetings/analyze", methods=["POST"])
@login_required
def api_analyze_meeting():
    data = request.get_json(silent=True) or {}
    title = data.get("title", "").strip() or "Team Meeting"
    meeting_date = data.get("meeting_date", "").strip()
    raw_notes = data.get("raw_notes", "").strip()

    if not raw_notes:
        return jsonify({"error": "Please paste or dictate meeting notes first."}), 400

    summary_md, action_items, used_live_ai = analyze_meeting_notes(title, meeting_date, raw_notes)

    conn = get_db_connection()
    cursor = conn.execute(
        """
        INSERT INTO meetings (user_id, title, meeting_date, raw_notes, summary_output, action_items_json)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (session["user_id"], title, meeting_date, raw_notes, summary_md, json.dumps(action_items)),
    )
    conn.commit()
    meeting_id = cursor.lastrowid
    conn.close()

    return jsonify({
        "id": meeting_id,
        "title": title,
        "summary": summary_md,
        "action_items": action_items,
        "used_live_ai": used_live_ai,
    })


@app.route("/api/meetings/import-actions", methods=["POST"])
@login_required
def api_import_meeting_actions():
    data = request.get_json(silent=True) or {}
    source_meeting = data.get("meeting_title", "Meeting").strip() or "Meeting"
    items = data.get("items", [])

    if not isinstance(items, list) or not items:
        return jsonify({"error": "No action items to import."}), 400

    conn = get_db_connection()
    saved_count = 0
    for item in items:
        task_text = str(item.get("task", "")).strip()
        if not task_text:
            continue
        owner = str(item.get("owner", "Team")).strip() or "Team"
        priority = str(item.get("priority", "Medium")).capitalize()
        if priority not in {"High", "Medium", "Low"}:
            priority = "Medium"
        due_date = str(item.get("due_date", "")).strip()

        conn.execute(
            """
            INSERT INTO action_items (user_id, task, owner, priority, due_date, source_meeting)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (session["user_id"], task_text, owner, priority, due_date, source_meeting),
        )
        saved_count += 1

    conn.commit()
    conn.close()
    return jsonify({"saved_count": saved_count})


@app.route("/meetings/delete/<int:meeting_id>", methods=["POST"])
@login_required
def delete_meeting(meeting_id):
    conn = get_db_connection()
    conn.execute("DELETE FROM meetings WHERE id = ? AND user_id = ?", (meeting_id, session["user_id"]))
    conn.commit()
    conn.close()
    flash("Meeting summary deleted.", "info")
    return redirect(url_for("meetings"))

@app.route("/health")
def health():
    return "OK", 200

if __name__ == "__main__":
    print(">>> WorkFlow AI v2 | Gemini Live:", is_gemini_configured())
    app.run(debug=True, port=5000)
