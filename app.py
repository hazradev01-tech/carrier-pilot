import os
import sqlite3
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path

from flask import Flask, jsonify, redirect, render_template, request, session, url_for, flash
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from pypdf import PdfReader
from docx import Document

load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "change-this-secret-before-deployment")
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
app.config["UPLOAD_FOLDER"] = os.path.join(app.root_path, "uploads")
app.config["DATABASE"] = os.path.join(app.root_path, "careerpilot.db")
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}

def get_db():
    conn = sqlite3.connect(app.config["DATABASE"])
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with get_db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE,
            phone TEXT DEFAULT '',
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user',
            created_at TEXT NOT NULL,
            last_login TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            score INTEGER NOT NULL,
            matched TEXT NOT NULL,
            missing TEXT NOT NULL,
            suggestions TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        """)

def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to continue.", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped

def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in first.", "error")
            return redirect(url_for("login"))
        with get_db() as conn:
            user = conn.execute("SELECT role FROM users WHERE id = ?", (session["user_id"],)).fetchone()
        if not user or user["role"] != "admin":
            return render_template("forbidden.html"), 403
        return view(*args, **kwargs)
    return wrapped

def extract_resume_text(path, ext):
    if ext == "pdf":
        return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
    if ext == "docx":
        return "\n".join(p.text for p in Document(path).paragraphs)
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()

STOP = {"and","the","for","with","you","your","are","this","that","from","have","has","will","our","their","they","was","were","but","not","all","any","can","who","what","when","where","how","into","about","job","role","work","team","years","year","using","use","required","preferred","ability","strong","good","excellent"}
def tokenize(text):
    import re
    return {w for w in re.findall(r"[a-zA-Z][a-zA-Z+#.]{1,}", text.lower()) if w not in STOP and len(w) > 2}

def analyze(resume_text, job_text):
    rw, jw = tokenize(resume_text), tokenize(job_text)
    matched, missing = sorted(rw & jw), sorted(jw - rw)
    score = round(len(matched) / len(jw) * 100) if jw else 0
    tips = []
    if missing:
        tips.append("If you genuinely have these skills, consider making them visible in your resume: " + ", ".join(missing[:12]) + ".")
    if "projects" not in resume_text.lower():
        tips.append("Consider adding a Projects section with tools used and measurable outcomes.")
    if not tips:
        tips.append("Good keyword coverage. Strengthen your bullets with specific actions and measurable results.")
    return {"score": score, "matched": matched, "missing": missing, "suggestions": tips,
            "resume_word_count": len(resume_text.split()), "job_word_count": len(job_text.split())}

@app.route("/")
def home():
    return render_template("home.html", logged_in=bool(session.get("user_id")))

@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("admin_dashboard" if session.get("role") == "admin" else "dashboard"))
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        with get_db() as conn:
            user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
            if user and check_password_hash(user["password_hash"], password):
                conn.execute("UPDATE users SET last_login = ? WHERE id = ?", (utc_now(), user["id"]))
                session.clear()
                session.update(user_id=user["id"], name=user["name"], email=user["email"], role=user["role"])
                return redirect(url_for("admin_dashboard" if user["role"] == "admin" else "dashboard"))
        flash("Email or password is incorrect.", "error")
    return render_template("auth.html", mode="login")

@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        phone = (request.form.get("phone") or "").strip()[:30]
        password = request.form.get("password") or ""
        confirm = request.form.get("confirmPassword") or ""
        if len(name) < 2 or "@" not in email:
            flash("Please enter your name and a valid email address.", "error")
        elif len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
        elif password != confirm:
            flash("Passwords do not match.", "error")
        else:
            try:
                with get_db() as conn:
                    cur = conn.execute("INSERT INTO users (name,email,phone,password_hash,role,created_at,last_login) VALUES (?,?,?,?,?,?,?)",
                        (name, email, phone, generate_password_hash(password), "user", utc_now(), utc_now()))
                    user_id = cur.lastrowid
                session.clear()
                session.update(user_id=user_id, name=name, email=email, role="user")
                return redirect(url_for("dashboard"))
            except sqlite3.IntegrityError:
                flash("An account with this email already exists. Please log in.", "error")
    return render_template("auth.html", mode="register")

@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.route("/dashboard")
@login_required
def dashboard():
    with get_db() as conn:
        user = dict(conn.execute("SELECT id,name,email,phone,role,created_at,last_login FROM users WHERE id=?", (session["user_id"],)).fetchone())
        history = [dict(r) for r in conn.execute("SELECT * FROM analyses WHERE user_id=? ORDER BY created_at DESC LIMIT 8", (session["user_id"],)).fetchall()]
    return render_template("dashboard.html", user=user, history=history)

@app.route("/analyze", methods=["POST"])
@login_required
def analyze_resume():
    uploaded = request.files.get("resume")
    job_text = (request.form.get("job_description") or "").strip()
    if not uploaded or not uploaded.filename or not job_text:
        flash("Choose a resume and paste a job description.", "error")
        return redirect(url_for("dashboard"))
    filename = secure_filename(uploaded.filename)
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        flash("Upload a PDF, DOCX, or TXT file.", "error")
        return redirect(url_for("dashboard"))
    path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    uploaded.save(path)
    try:
        resume_text = extract_resume_text(path, ext)
        if not resume_text.strip():
            raise ValueError("No readable text found. Scanned PDFs need OCR.")
        result = analyze(resume_text, job_text)
        import json
        with get_db() as conn:
            conn.execute("INSERT INTO analyses (user_id,filename,score,matched,missing,suggestions,created_at) VALUES (?,?,?,?,?,?,?)",
                (session["user_id"], filename, result["score"], json.dumps(result["matched"]), json.dumps(result["missing"]), json.dumps(result["suggestions"]), utc_now()))
        return render_template("result.html", result=result)
    except Exception as exc:
        flash(f"Analysis failed: {exc}", "error")
        return redirect(url_for("dashboard"))
    finally:
        if os.path.exists(path): os.remove(path)

@app.route("/admin")
@admin_required
def admin_dashboard():
    with get_db() as conn:
        users = [dict(r) for r in conn.execute("SELECT u.*, (SELECT COUNT(*) FROM analyses a WHERE a.user_id=u.id) AS total_analyses FROM users u ORDER BY created_at DESC").fetchall()]
        analyses = [dict(r) for r in conn.execute("SELECT a.*,u.email AS user_email FROM analyses a JOIN users u ON u.id=a.user_id ORDER BY a.created_at DESC LIMIT 30").fetchall()]
        total_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        total_analyses = conn.execute("SELECT COUNT(*) FROM analyses").fetchone()[0]
        avg_score = round(conn.execute("SELECT AVG(score) FROM analyses").fetchone()[0] or 0)
    return render_template("admin.html", users=users, analyses=analyses, total_users=total_users, total_analyses=total_analyses, avg_score=avg_score)

@app.route("/admin/data.json")
@admin_required
def admin_json():
    with get_db() as conn:
        users = conn.execute("SELECT u.id,u.name,u.email,u.phone,u.created_at,u.last_login,COUNT(a.id) AS total_analyses FROM users u LEFT JOIN analyses a ON a.user_id=u.id GROUP BY u.id").fetchall()
        analyses = conn.execute("SELECT a.id,a.filename,a.score,a.created_at,u.email AS user_email FROM analyses a JOIN users u ON u.id=a.user_id ORDER BY a.created_at DESC").fetchall()
    return jsonify({"users": {str(r["id"]): dict(r) for r in users}, "analyses": {str(r["id"]): dict(r) for r in analyses}})

@app.errorhandler(413)
def too_large(_):
    flash("Maximum upload size is 5 MB.", "error")
    return redirect(url_for("dashboard"))

init_db()
if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "false").lower() == "true")
