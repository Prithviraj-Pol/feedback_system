import os
from functools import wraps
from pathlib import Path
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename
from database import init_db, get_db, seed_questions
from analysis import build_analysis

BASE_DIR = Path(__file__).resolve().parent
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
MAX_IMAGE_BYTES = 3 * 1024 * 1024

def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-this-secret-key"),
        DATABASE=str(BASE_DIR / "feedback_system.db"),
        UPLOAD_FOLDER=str(BASE_DIR / "uploads"),
        MAX_CONTENT_LENGTH=MAX_IMAGE_BYTES,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "0") == "1",
        PERMANENT_SESSION_LIFETIME=1800,
    )
    if test_config:
        app.config.update(test_config)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    init_db(app.config["DATABASE"])
    seed_questions(app.config["DATABASE"])

    @app.before_request
    def csrf_protect():
        if request.method == "POST":
            token = session.get("csrf_token")
            supplied = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
            if not token or not supplied or token != supplied:
                abort(400, description="CSRF validation failed")

    @app.context_processor
    def inject_csrf():
        import secrets
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_urlsafe(32)
        return {"csrf_token": session["csrf_token"]}

    def login_required(role=None):
        def decorator(fn):
            @wraps(fn)
            def wrapped(*args, **kwargs):
                if not session.get("user_id"):
                    return redirect(url_for("participant_login" if role == "participant" else "admin_login"))
                if role and session.get("role") != role:
                    abort(403)
                return fn(*args, **kwargs)
            return wrapped
        return decorator

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.route("/admin/login", methods=["GET", "POST"])
    def admin_login():
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            db = get_db(app.config["DATABASE"])
            admin = db.execute("SELECT * FROM admin WHERE username = ?", (username,)).fetchone()
            if admin and check_password_hash(admin["password_hash"], password):
                session.clear()
                session["user_id"], session["role"] = admin["admin_id"], "admin"
                flash("Welcome to the admin dashboard.", "success")
                return redirect(url_for("admin_dashboard"))
            flash("Invalid admin credentials.", "danger")
        return render_template("login.html", title="Admin Login", role="admin")

    @app.route("/participant/register", methods=["GET", "POST"])
    def participant_register():
        if request.method == "POST":
            name = request.form.get("full_name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            if len(name) < 2 or len(password) < 10 or "@" not in email:
                flash("Enter a valid name/email and a password of at least 10 characters.", "danger")
            else:
                db = get_db(app.config["DATABASE"])
                try:
                    db.execute(
                        "INSERT INTO participants(full_name,email,password_hash) VALUES(?,?,?)",
                        (name, email, generate_password_hash(password))
                    )
                    db.commit()
                    flash("Registration successful. Please log in.", "success")
                    return redirect(url_for("participant_login"))
                except Exception:
                    db.rollback()
                    flash("That email may already be registered.", "danger")
        return render_template("register.html")

    @app.route("/participant/login", methods=["GET", "POST"])
    def participant_login():
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            db = get_db(app.config["DATABASE"])
            participant = db.execute("SELECT * FROM participants WHERE email = ?", (email,)).fetchone()
            if participant and check_password_hash(participant["password_hash"], password):
                session.clear()
                session["user_id"], session["role"] = participant["participant_id"], "participant"
                flash("Login successful.", "success")
                return redirect(url_for("participant_dashboard"))
            flash("Invalid participant credentials.", "danger")
        return render_template("login.html", title="Participant Login", role="participant")

    @app.get("/participant/dashboard")
    @login_required("participant")
    def participant_dashboard():
        db = get_db(app.config["DATABASE"])
        done = db.execute(
            "SELECT 1 FROM feedback_submissions WHERE participant_id=? AND submission_status='submitted'",
            (session["user_id"],)
        ).fetchone()
        return render_template("participant_dashboard.html", submitted=bool(done))

    @app.get("/participant/feedback")
    @login_required("participant")
    def feedback():
        db = get_db(app.config["DATABASE"])
        questions = db.execute("SELECT * FROM questions WHERE is_active=1 ORDER BY question_order").fetchall()
        if len(questions) != 5:
            abort(500, description="The questionnaire must contain exactly five active questions.")
        return render_template("feedback.html", questions=questions)

    @app.post("/participant/feedback/submit")
    @login_required("participant")
    def submit_feedback():
        db = get_db(app.config["DATABASE"])
        existing = db.execute(
            "SELECT 1 FROM feedback_submissions WHERE participant_id=? AND submission_status='submitted'",
            (session["user_id"],)
        ).fetchone()
        if existing:
            flash("A feedback submission already exists for your account.", "warning")
            return redirect(url_for("participant_dashboard"))

        questions = db.execute("SELECT * FROM questions WHERE is_active=1 ORDER BY question_order").fetchall()
        if len(questions) != 5:
            abort(500, description="Questionnaire configuration error.")
        answers = []
        for q in questions:
            answer = request.form.get(f"q_{q['question_id']}", "").strip()
            if q["question_order"] <= 4 and answer not in {
                "Strongly Agree", "Agree", "Neutral", "Disagree", "Strongly Disagree"
            }:
                flash("Please answer all five questions using the available choices.", "danger")
                return redirect(url_for("feedback"))
            if q["question_order"] == 5 and answer not in {"Yes", "No"}:
                flash("Please answer all five questions.", "danger")
                return redirect(url_for("feedback"))
            topic = request.form.get("training_topic", "").strip() if q["question_order"] == 5 and answer == "Yes" else ""
            if q["question_order"] == 5 and answer == "Yes" and not topic:
                flash("Please specify the topic for further training.", "danger")
                return redirect(url_for("feedback"))
            sentiment = {"Strongly Agree": "positive", "Agree": "positive", "Neutral": "neutral",
                         "Disagree": "negative", "Strongly Disagree": "negative"}.get(answer, "not_applicable")
            answers.append((q["question_id"], answer, sentiment, topic[:500]))

        try:
            db.execute("BEGIN")
            cur = db.execute(
                "INSERT INTO feedback_submissions(participant_id, submitted_at, submission_status) VALUES(?, CURRENT_TIMESTAMP, 'submitted')",
                (session["user_id"],)
            )
            submission_id = cur.lastrowid
            db.executemany(
                "INSERT INTO feedback_answers(submission_id,question_id,answer_text,sentiment,additional_training_topic) VALUES(?,?,?,?,?)",
                [(submission_id, *a) for a in answers]
            )
            db.commit()
        except Exception:
            db.rollback()
            app.logger.exception("Feedback transaction failed")
            abort(500)
        flash("Your feedback has been submitted successfully.", "success")
        return redirect(url_for("participant_success"))

    @app.get("/participant/success")
    @login_required("participant")
    def participant_success():
        return render_template("success.html")

    @app.get("/admin/dashboard")
    @login_required("admin")
    def admin_dashboard():
        db = get_db(app.config["DATABASE"])
        stats = {
            "participants": db.execute("SELECT COUNT(*) FROM participants").fetchone()[0],
            "submissions": db.execute("SELECT COUNT(*) FROM feedback_submissions WHERE submission_status='submitted'").fetchone()[0],
        }
        analysis = build_analysis(db)
        return render_template("admin_dashboard.html", stats=stats, analysis=analysis)

    @app.get("/admin/feedback")
    @login_required("admin")
    def admin_feedback():
        db = get_db(app.config["DATABASE"])
        rows = db.execute("""
            SELECT p.full_name, p.email, s.submitted_at, q.question_order, q.question_text,
                   a.answer_text, a.sentiment, a.additional_training_topic
            FROM feedback_submissions s
            JOIN participants p ON p.participant_id=s.participant_id
            JOIN feedback_answers a ON a.submission_id=s.submission_id
            JOIN questions q ON q.question_id=a.question_id
            WHERE s.submission_status='submitted'
            ORDER BY s.submitted_at DESC, p.full_name, q.question_order
        """).fetchall()
        return render_template("admin_feedback.html", rows=rows)

    @app.get("/admin/analysis")
    @login_required("admin")
    def admin_analysis():
        db = get_db(app.config["DATABASE"])
        return render_template("analysis.html", analysis=build_analysis(db))

    @app.get("/admin/results")
    @login_required("admin")
    def admin_results():
        db = get_db(app.config["DATABASE"])
        return render_template("results.html", analysis=build_analysis(db))

    @app.route("/admin/questions/<int:question_id>/image", methods=["POST"])
    @login_required("admin")
    def upload_question_image(question_id):
        db = get_db(app.config["DATABASE"])
        q = db.execute("SELECT question_id FROM questions WHERE question_id=?", (question_id,)).fetchone()
        file = request.files.get("image")
        if not q or not file or not file.filename:
            abort(400)
        filename = secure_filename(file.filename)
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if ext not in ALLOWED_EXTENSIONS:
            abort(400, description="Only PNG, JPG, JPEG and WEBP images are allowed.")
        # Check actual file signature rather than trusting the extension.
        head = file.stream.read(12)
        file.stream.seek(0)
        valid = (head.startswith(b"\x89PNG\r\n\x1a\n") or head.startswith(b"\xff\xd8\xff")
                 or (head[:4] == b"RIFF" and head[8:12] == b"WEBP"))
        if not valid:
            abort(400, description="The uploaded file is not a valid supported image.")
        safe_name = f"question_{question_id}.{ext}"
        file.save(str(Path(app.config["UPLOAD_FOLDER"]) / safe_name))
        db.execute("UPDATE questions SET image_path=? WHERE question_id=?", (f"/uploads/{safe_name}", question_id))
        db.commit()
        flash("Question image updated.", "success")
        return redirect(url_for("admin_analysis"))

    @app.get("/uploads/<path:filename>")
    def uploaded_file(filename):
        from flask import send_from_directory
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename, as_attachment=False)

    @app.get("/logout")
    def logout():
        session.clear()
        flash("You have been logged out.", "success")
        return redirect(url_for("index"))

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(413)
    @app.errorhandler(500)
    def handle_error(error):
        code = getattr(error, "code", 500)
        return render_template("error.html", code=code, message=getattr(error, "description", "Something went wrong.")), code

    return app

app = create_app()
if __name__ == "__main__":
    # Local development only. Use a production WSGI server for deployment.
    app.run(host="127.0.0.1", port=5000, debug=False)
