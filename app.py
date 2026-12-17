import os
import re
from datetime import datetime
from pathlib import Path

import pdfplumber
import docx2txt
import spacy
from dotenv import load_dotenv
from sqlalchemy import or_
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / '.env')
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-this-secret-key")
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
    "DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/resume_parser"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024
app.config["UPLOAD_FOLDER"] = str(UPLOAD_DIR)

db = SQLAlchemy(app)
ALLOWED_EXTENSIONS = {"pdf", "docx"}

# Load the small English model when installed. The parser still works with
# rule-based fallbacks if the model is unavailable.
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    nlp = None

SKILL_KEYWORDS = {
    "python", "java", "javascript", "typescript", "c", "c++", "c#", "sql",
    "postgresql", "mysql", "mongodb", "flask", "django", "fastapi", "react",
    "node.js", "html", "css", "bootstrap", "git", "github", "docker",
    "kubernetes", "aws", "azure", "machine learning", "deep learning",
    "data analysis", "pandas", "numpy", "scikit-learn", "tensorflow",
    "pytorch", "spacy", "nlp", "excel", "power bi", "tableau", "linux",
    "rest api", "problem solving", "communication"
}

EDUCATION_TERMS = [
    "b.tech", "bachelor of technology", "b.e.", "bachelor of engineering",
    "b.sc", "bachelor of science", "bca", "mca", "m.tech", "mba",
    "m.sc", "master of science", "12th", "10th", "higher secondary",
    "secondary school", "diploma", "phd", "bachelor", "master"
]

class Candidate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False, default="Not identified")
    email = db.Column(db.String(255), index=True)
    phone = db.Column(db.String(40))
    skills = db.Column(db.Text, default="")
    education = db.Column(db.Text, default="")
    resume_filename = db.Column(db.String(255), nullable=False)
    extracted_text = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def skill_list(self):
        return [s.strip() for s in (self.skills or "").split(",") if s.strip()]

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_text(filepath):
    suffix = Path(filepath).suffix.lower()
    if suffix == ".pdf":
        pages = []
        with pdfplumber.open(filepath) as pdf:
            for page in pdf.pages:
                pages.append(page.extract_text() or "")
        return "\n".join(pages)
    if suffix == ".docx":
        return docx2txt.process(filepath) or ""
    raise ValueError("Only PDF and DOCX files are supported.")

def parse_resume(text):
    clean_text = re.sub(r"[ \t]+", " ", text)
    email_match = re.search(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", clean_text)
    phone_match = re.search(r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)", clean_text)

    name = "Not identified"
    if nlp:
        doc = nlp(clean_text[:100000])
        people = [ent.text.strip() for ent in doc.ents if ent.label_ == "PERSON"]
        if people:
            name = people[0][:160]

    # Name fallback: inspect the first few non-empty lines.
    if name == "Not identified":
        for line in [x.strip() for x in clean_text.splitlines() if x.strip()][:6]:
            if (2 <= len(line.split()) <= 4 and len(line) <= 60
                    and not re.search(r"[@\d|:]", line)
                    and not any(word in line.lower() for word in
                                ["resume", "curriculum vitae", "email", "phone"])):
                name = line[:160]
                break

    lower = clean_text.lower()
    found_skills = sorted(
        [skill for skill in SKILL_KEYWORDS
         if re.search(r"(?<![a-z0-9+#.])" + re.escape(skill) + r"(?![a-z0-9+#.])", lower)],
        key=str.lower
    )

    education_lines = []
    for line in clean_text.splitlines():
        line = line.strip()
        if line and any(term in line.lower() for term in EDUCATION_TERMS):
            education_lines.append(line[:300])
    education = " | ".join(dict.fromkeys(education_lines))[:2000]

    return {
        "name": name,
        "email": email_match.group(0) if email_match else "",
        "phone": phone_match.group(0).strip() if phone_match else "",
        "skills": ", ".join(found_skills),
        "education": education or "Not identified"
    }

@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    query = Candidate.query
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(
                Candidate.name.ilike(like),
                Candidate.email.ilike(like),
                Candidate.skills.ilike(like),
                Candidate.education.ilike(like)
            )
        )
    candidates = query.order_by(Candidate.created_at.desc()).all()
    return render_template("index.html", candidates=candidates, q=q)

@app.route("/upload", methods=["POST"])
def upload():
    file = request.files.get("resume")
    if not file or not file.filename:
        flash("Please choose a resume file.", "error")
        return redirect(url_for("index"))
    if not allowed_file(file.filename):
        flash("Unsupported format. Upload a PDF or DOCX file.", "error")
        return redirect(url_for("index"))

    safe_name = secure_filename(file.filename)
    stored_name = f"{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}_{safe_name}"
    path = UPLOAD_DIR / stored_name
    file.save(path)

    try:
        extracted = extract_text(str(path))
        if not extracted.strip():
            raise ValueError("No readable text found. The PDF may be scanned; OCR is not included.")
        details = parse_resume(extracted)
        candidate = Candidate(
            name=details["name"],
            email=details["email"],
            phone=details["phone"],
            skills=details["skills"],
            education=details["education"],
            resume_filename=safe_name,
            extracted_text=extracted[:50000]
        )
        db.session.add(candidate)
        db.session.commit()
        flash(f"Resume processed successfully for {candidate.name}.", "success")
    except Exception as exc:
        db.session.rollback()
        path.unlink(missing_ok=True)
        flash(f"Could not process resume: {exc}", "error")
    return redirect(url_for("index"))

@app.route("/candidate/<int:candidate_id>")
def candidate_detail(candidate_id):
    candidate = Candidate.query.get_or_404(candidate_id)
    return render_template("detail.html", candidate=candidate)

@app.route("/candidate/<int:candidate_id>/delete", methods=["POST"])
def delete_candidate(candidate_id):
    candidate = Candidate.query.get_or_404(candidate_id)
    db.session.delete(candidate)
    db.session.commit()
    flash("Candidate record deleted.", "success")
    return redirect(url_for("index"))

@app.cli.command("init-db")
def init_db():
    """Create database tables."""
    db.create_all()
    print("Database tables created.")

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(host="127.0.0.1", port=5000, debug=True)
