from flask import Flask, render_template, request, send_file
from PyPDF2 import PdfReader
from report_generator import generate_pdf
import os
import re
import mysql.connector

db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="swaliha@27",
    database="resume_analyzer"
)

cursor = db.cursor()

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

last_report = {}

skills_list = [
    "python",
    "java",
    "c++",
    "sql",
    "mysql",
    "html",
    "css",
    "javascript",
    "react",
    "nodejs",
    "flask",
    "django",
    "git",
    "github"
]

skill_categories = {
    "Programming": ["python", "java", "c++"],
    "Database": ["sql", "mysql"],
    "Web Development": [
        "html",
        "css",
        "javascript",
        "react",
        "nodejs",
        "flask",
        "django"
    ],
    "Tools": ["git", "github"]
}


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():

    global last_report

    file = request.files["resume"]

    if not file:
        return "No File Selected"

    filepath = os.path.join(
        app.config["UPLOAD_FOLDER"],
        file.filename
    )

    file.save(filepath)

    reader = PdfReader(filepath)

    text = ""

    for page in reader.pages:

        page_text = page.extract_text()

        if page_text:
            text += page_text

    text_lower = text.lower()

    # Name Extraction
    lines = text.split("\n")

    name = "Not Found"

    if len(lines) > 0:
        name = lines[0].strip()

    # Email Extraction
    email_match = re.search(
        r'[\w\.-]+@[\w\.-]+\.\w+',
        text
    )

    email = (
        email_match.group()
        if email_match
        else "Not Found"
    )

    # Phone Extraction
    phone_match = re.search(
        r'(\+91[\-\s]?)?[6-9]\d{9}',
        text
    )

    phone = (
        phone_match.group()
        if phone_match
        else "Not Found"
    )

    # Skills Detection
    found_skills = []

    for skill in skills_list:

        if skill in text_lower:
            found_skills.append(skill)

    # Better ATS Score

    ats_score = 0

    ats_score += len(found_skills) * 5

    if email != "Not Found":
        ats_score += 15

    if phone != "Not Found":
        ats_score += 15

    if name != "Not Found":
        ats_score += 10

    if len(text) > 1000:
        ats_score += 20

    ats_score = min(ats_score, 100)

    # Missing Skills

    missing_skills = []

    for skill in skills_list:

        if skill not in found_skills:
            missing_skills.append(skill)

    # Suggestions

    suggestions = []

    if "github" not in found_skills:
        suggestions.append("Add GitHub Profile")

    if "react" not in found_skills:
        suggestions.append("Learn React")

    if "sql" not in found_skills:
        suggestions.append("Add SQL Skills")

    if len(found_skills) < 5:
        suggestions.append("Add More Technical Skills")

    if ats_score < 70:
        suggestions.append("Add More Projects")

    # Summary

    summary = (
        f"Candidate has {len(found_skills)} detected technical skills. "
        f"ATS Score is {ats_score}%. "
        f"Resume contains contact details and technical information."
    )

    # Store For PDF

    last_report = {
        "name": name,
        "email": email,
        "phone": phone,
        "score": ats_score,
        "skills": found_skills,
        "missing_skills": missing_skills
    }
#    # Save Resume Data into MySQL

    insert_query = """
    INSERT INTO resumes (name, email, phone, ats_score)
    VALUES (%s, %s, %s, %s)
    """

    cursor.execute(
        insert_query,
        (
            name,
            email,
            phone,
            ats_score
        )
    )

    db.commit()

    return render_template(
        "result.html",
        score=ats_score,
        skills=found_skills,
        missing_skills=missing_skills,
        name=name,
        email=email,
        phone=phone,
        summary=summary,
        suggestions=suggestions,
        categories=skill_categories
    )


@app.route("/download-pdf")
def download_pdf():

    filename = "resume_report.pdf"

    generate_pdf(
        filename,
        last_report["name"],
        last_report["email"],
        last_report["phone"],
        last_report["score"],
        last_report["skills"],
        last_report["missing_skills"]
    )

    return send_file(
        filename,
        as_attachment=True
    )


if __name__ == "__main__":
    app.run(debug=True)