from flask import (
    Flask,
    render_template,
    request,
    send_file,
    redirect,
    url_for,
    session,
    flash
)

from PyPDF2 import PdfReader
from report_generator import generate_pdf
from resume_parser import parse_resume
from ats_engine import calculate_ats_score

import os
import re
import mysql.connector

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

app = Flask(__name__)
app.secret_key = "resume_analyzer_secret_key"

UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="swaliha@27",
    database="resume_analyzer"
)

cursor = db.cursor()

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
    "Programming": [
        "python",
        "java",
        "c++"
    ],
    "Database": [
        "sql",
        "mysql"
    ],
    "Web Development": [
        "html",
        "css",
        "javascript",
        "react",
        "nodejs",
        "flask",
        "django"
    ],
    "Tools": [
        "git",
        "github"
    ]
}

# ===========================
# SIGNUP
# ===========================

@app.route("/signup", methods=["GET", "POST"])
def signup():

    if request.method == "POST":

        username = request.form["username"].strip()
        email = request.form["email"].strip()
        password = request.form["password"]

        cursor.execute(
            "SELECT * FROM users WHERE email=%s",
            (email,)
        )

        existing_user = cursor.fetchone()

        if existing_user:
            flash("Email already exists!")
            return redirect(url_for("signup"))

        hashed_password = generate_password_hash(password)

        cursor.execute(
            """
            INSERT INTO users
            (username,email,password)
            VALUES(%s,%s,%s)
            """,
            (
                username,
                email,
                hashed_password
            )
        )

        db.commit()

        flash("Account Created Successfully")
        return redirect(url_for("login"))
        return render_template("signup.html")


# ===========================
# LOGIN
# ===========================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"].strip()
        password = request.form["password"]

        cursor.execute(
            "SELECT * FROM users WHERE email=%s",
            (email,)
        )

        user = cursor.fetchone()

        if user:

            if check_password_hash(
                user[3],
                password
            ):

                session["user_id"] = user[0]
                session["username"] = user[1]

                flash("Login Successful")

                return redirect(url_for("home"))

        flash("Invalid Email or Password")

    return render_template("login.html")


# ===========================
# LOGOUT
# ===========================

@app.route("/logout")
def logout():

    session.clear()

    flash("Logged Out Successfully")

    return redirect(url_for("login"))


# ===========================
# HOME
# ===========================

@app.route("/")
def home():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template(
        "index.html",
        username=session["username"]
    )


# ===========================
# UPLOAD
# ===========================

@app.route("/upload", methods=["POST"])
def upload():

    global last_report

    if "user_id" not in session:
        return redirect(url_for("login"))

    file = request.files["resume"]

    if not file:
        return "No File Selected"

    filepath = os.path.join(
        app.config["UPLOAD_FOLDER"],
        file.filename
    )

    file.save(filepath)
    print("STEP 1 - File Saved")

    resume = parse_resume(filepath)
    print("STEP 2 - Resume Parsed")

    text = resume["text"]
    name = resume["name"]
    email = resume["email"]
    phone = resume["phone"]
    found_skills = resume["found_skills"]
    missing_skills = resume["missing_skills"]
    linkedin = resume["linkedin"]
    github = resume["github"]

    ats_score = calculate_ats_score(
        found_skills,
        name,
        email,
        phone,
        text
    )
    print("STEP 3 - ATS Calculated")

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

    summary = (
        f"Candidate has {len(found_skills)} detected technical skills. "
        f"ATS Score is {ats_score}%. "
        f"Resume contains contact details and technical information."
    )

    last_report = {
        "name": name,
        "email": email,
        "phone": phone,
        "score": ats_score,
        "skills": found_skills,
        "missing_skills": missing_skills
    }

    cursor.execute(
        """
        INSERT INTO resumes
        (user_id, name, email, phone, ats_score)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (
            session["user_id"],
            name,
            email,
            phone,
            ats_score
        )
    )

    db.commit()

    print("STEP 4 - DB Saved")
    print("STEP 5 - Rendering Result")

    return render_template(
        "result.html",
        score=ats_score,
        skills=found_skills,
        missing_skills=missing_skills,
        name=name,
        email=email,
        phone=phone,
        summary=summary,
        linkedin=linkedin,
        github=github,
        suggestions=suggestions,
        categories=skill_categories
    )
# ===========================
# HISTORY
# ===========================

@app.route("/history")
def history():

    if "user_id" not in session:
        return redirect(url_for("login"))

    cursor.execute(
        """
        SELECT *
        FROM resumes
        WHERE user_id=%s
        ORDER BY id DESC
        """,
        (session["user_id"],)
    )

    resumes = cursor.fetchall()

    return render_template(
        "history.html",
        resumes=resumes
    )


# ===========================
# DOWNLOAD PDF
# ===========================

@app.route("/download-pdf")
def download_pdf():

    global last_report

    if not last_report:
        flash("Please analyze a resume first.")
        return redirect(url_for("home"))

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
        as_attachment=True,
        download_name="AI_Resume_Report.pdf"
    )


# ===========================
# MAIN
# ===========================

if __name__ == "__main__":
    app.run(debug=True)