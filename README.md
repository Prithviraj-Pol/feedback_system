# Online Feedback Collection and Intelligent Analysis System

A Python Flask + SQLite prototype with separate Admin and Participant modules.

## Technology

- Python 3.10+
- Flask
- SQLite3 (built into Python)
- HTML, CSS, JavaScript, Bootstrap 5
- pytest for tests

No PostgreSQL, MySQL, FastAPI, React or Node.js is used. Bootstrap is loaded from a CDN in the starter UI; download it locally if the deployment environment must be fully offline.

## SSP-inspired 60-30-10 colour system

The visual theme is inspired by publicly documented Karnataka SSP portal screenshots: blue primary actions, green student-login/success actions, and a dark navigation header. This is an original project theme, not an official SSP interface.

- 60%: white and light neutral backgrounds
- 30%: government-style blue/navy navigation, headings and primary controls
- 10%: green success accents and saffron/orange highlights

Reference for the broad SSP colour cues: Karnataka SSP user-manual screenshots show blue account creation and green student login controls: https://presidencyuniversity.in/assets/PDF/User-Manual.pdf

## Setup (Windows PowerShell)

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps
pip install -r requirements.txt
$env:SECRET_KEY = "replace-this-with-a-long-random-secret"
python run.py
```

Open http://127.0.0.1:5000

## Default admin for first local run

- Username: `admin`
- Password: `ChangeMe123!`

Change this immediately. The starter creates this account only when the admin table is empty. Do not deploy with the default credentials. For a real deployment, add a secure admin bootstrap command and remove the default seed credential.

## Test

```powershell
pytest -q
```

## Core workflow

1. Register a participant.
2. Log in as participant.
3. Answer the five questions sequentially.
4. Submit feedback.
5. Log in as admin.
6. Review participant responses and analysis.

## Security and validation included

- Password hashing using Werkzeug.
- Parameterized SQLite queries.
- Role checks for admin and participant pages.
- CSRF token validation for POST requests.
- HttpOnly and SameSite session cookies.
- SQLite foreign-key enforcement and transactional submission.
- Unique participant email and unique answer per submission/question.
- Image extension and file-signature checks.
- Image upload size limit.
- Basic input validation and escaped template output.
- Debug mode disabled in the run script.

## Security limitations / production hardening

This is a mini-project starter, not a formally audited production system. Before public deployment:

- Replace the default admin setup with a secure one-time admin creation command.
- Set a strong random SECRET_KEY and COOKIE_SECURE=1 behind HTTPS.
- Add login rate limiting and account lockout.
- Add password reset and email verification if needed.
- Use a production WSGI server and secure reverse proxy.
- Add Content-Security-Policy and other security headers.
- Add malware scanning for uploaded files and store uploads outside the public web root.
- Consider image re-encoding with Pillow to remove metadata and validate actual content.
- Add database backup/restore procedures and audit logging.
- Review privacy/consent, retention, and access policies.
- Run dependency scanning, static analysis, and a professional penetration test before real-world use.

## Important questionnaire logic

Questions 1–4 use a five-point Likert scale. Question 5 uses Yes/No and asks for a topic if Yes. The first four questions are classified as positive/neutral/negative. Question 5 is reported separately and is not incorrectly treated as sentiment.

## Project structure

- `app.py`: Flask routes, sessions, access control and upload handling
- `database.py`: SQLite schema and seed data
- `analysis.py`: database-driven feedback analysis
- `templates/`: server-rendered HTML
- `static/`: CSS and JavaScript
- `tests/`: basic security and functional tests
