# Automated Resume Parser

A Flask-based resume parsing and candidate search application. It extracts candidate name, email, phone, skills, and education from PDF/DOCX resumes and stores structured records in PostgreSQL.

## Features

- Upload PDF and DOCX resumes (10 MB maximum).
- Extract PDF text with `pdfplumber` and DOCX text with `docx2txt`.
- Identify likely person names with spaCy NER, plus a rule-based fallback.
- Extract email addresses, phone numbers, skills, and education lines.
- Save candidate records in PostgreSQL.
- Search candidates by name, email, skills, or education.
- View candidate profiles and delete records.
- Responsive dashboard UI.

## Technology stack

Python · Flask · spaCy · PDFPlumber · PostgreSQL · Flask-SQLAlchemy · HTML · CSS

## Requirements

- Python 3.10+
- PostgreSQL 13+
- Internet access for the first-time spaCy model download

## Setup (Windows / macOS / Linux)

### 1. Clone the repository

```bash
git clone https://github.com/YOUR-USERNAME/automated-resume-parser.git
cd automated-resume-parser
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
```

Windows:
```bash
.venv\\Scripts\\activate
```

macOS/Linux:
```bash
source .venv/bin/activate
```

### 3. Install dependencies and spaCy language model

```bash
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

### 4. Create the PostgreSQL database

Open `psql` or pgAdmin and run:

```sql
CREATE DATABASE resume_parser;
```

### 5. Configure environment variables

Copy `.env.example` to `.env` and update the database username/password:

```env
SECRET_KEY=your-long-random-secret
DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/resume_parser
```

### 6. Run the application

```bash
flask --app app init-db
flask --app app run --debug
```

Open http://127.0.0.1:5000 in your browser.

You can also run `python app.py`; it creates the tables automatically for local development.

## Project structure

```text
automated-resume-parser/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── templates/
│   ├── index.html
│   └── detail.html
├── static/
│   └── style.css
└── uploads/
    └── .gitkeep
```

## How it works

1. A recruiter uploads a PDF or DOCX resume.
2. The text extraction layer reads the document.
3. The parser detects contact details, likely name, skills, and education.
4. Flask-SQLAlchemy saves the extracted fields in PostgreSQL.
5. The dashboard displays candidate records and supports keyword search.

## Important limitations and responsible use

- This is an educational internship project/prototype, not a production hiring decision system.
- Scanned/image-only PDFs need OCR; OCR is not included in this version.
- Resume layouts vary. Name and education extraction are heuristic and should be reviewed by a human.
- The skill list is a starter dictionary and should be expanded for the target roles.
- Do not use extracted data as the sole basis for hiring decisions. Obtain appropriate consent, restrict access, and define a retention/deletion policy.
- Uploaded resume files are stored locally in `uploads/`; extracted text is stored in the database. Do not commit real resumes or `.env` to GitHub.

## Future enhancements

- OCR support for scanned resumes.
- Admin login and role-based access.
- Export filtered candidates to CSV/Excel.
- Configurable skill taxonomy and job-description matching.
- Background processing for large batches.
- Automated tests and deployment configuration.

## Internship submission summary

**Project:** Automated Resume Parser  
**Objective:** Build a system that extracts and categorizes candidate information from PDF/DOCX resumes and stores it in a searchable PostgreSQL database.  
**Modules:** Resume upload, text extraction, information parsing, database storage, candidate search, candidate profile.  
**Outcome:** A working web application demonstrating document processing, NLP-based entity extraction, backend development, and relational database integration.
