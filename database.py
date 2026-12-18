import sqlite3
from pathlib import Path

def get_db(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn

def init_db(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = get_db(path)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS admin (
        admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS participants (
        participant_id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE COLLATE NOCASE,
        password_hash TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS questions (
        question_id INTEGER PRIMARY KEY AUTOINCREMENT,
        question_text TEXT NOT NULL,
        image_path TEXT,
        question_order INTEGER NOT NULL UNIQUE,
        question_type TEXT NOT NULL,
        is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0,1))
    );
    CREATE TABLE IF NOT EXISTS feedback_submissions (
        submission_id INTEGER PRIMARY KEY AUTOINCREMENT,
        participant_id INTEGER NOT NULL,
        submitted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        submission_status TEXT NOT NULL CHECK(submission_status IN ('draft','submitted')),
        FOREIGN KEY(participant_id) REFERENCES participants(participant_id)
    );
    CREATE TABLE IF NOT EXISTS feedback_answers (
        answer_id INTEGER PRIMARY KEY AUTOINCREMENT,
        submission_id INTEGER NOT NULL,
        question_id INTEGER NOT NULL,
        answer_text TEXT NOT NULL,
        sentiment TEXT NOT NULL,
        additional_training_topic TEXT,
        UNIQUE(submission_id, question_id),
        FOREIGN KEY(submission_id) REFERENCES feedback_submissions(submission_id) ON DELETE CASCADE,
        FOREIGN KEY(question_id) REFERENCES questions(question_id)
    );
    CREATE INDEX IF NOT EXISTS idx_submissions_participant ON feedback_submissions(participant_id);
    CREATE INDEX IF NOT EXISTS idx_answers_question ON feedback_answers(question_id);
    """)
    db.commit()
    db.close()

def seed_questions(path):
    questions = [
        ("Whether the topics are covered as per the plan?", 1, "likert"),
        ("How would you rate your understanding and knowledge gained from the resource person?", 2, "likert"),
        ("Were the topics covered in both theory and hands-on sessions helpful?", 3, "likert"),
        ("Are the topics supportive for examination preparation?", 4, "likert"),
        ("Do you need specific training on any particular topic further?", 5, "yes_no"),
    ]
    db = get_db(path)
    for text, order, kind in questions:
        db.execute(
            "INSERT OR IGNORE INTO questions(question_text,question_order,question_type) VALUES(?,?,?)",
            (text, order, kind)
        )
    db.commit()
    # Create an initial admin only when no admin exists. Change password immediately.
    if not db.execute("SELECT 1 FROM admin LIMIT 1").fetchone():
        from werkzeug.security import generate_password_hash
        db.execute("INSERT INTO admin(username,password_hash) VALUES(?,?)",
                   ("admin", generate_password_hash("ChangeMe123!")))
        db.commit()
    db.close()
