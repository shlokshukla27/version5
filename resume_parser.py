import re
import easyocr
import numpy as np
import pdfplumber

from PyPDF2 import PdfReader
from pdf2image import convert_from_path
from skills_database import skills_list

# OCR Reader (Only One Time Load)
reader = easyocr.Reader(
    ['en'],
    gpu=False
)

# Poppler Path
POPPLER_PATH = r"C:\poppler\poppler-26.02.0\Library\bin"


def parse_resume(filepath):

    text = ""

    print("\nChecking Resume...")

    # --------------------------
    # 1. Try PyPDF2
    # --------------------------

    try:

        pdf = PdfReader(filepath)

        for page in pdf.pages:

            page_text = page.extract_text()

            if page_text:
                text += page_text

    except Exception:

        pass
        # --------------------------
    # 2. Try pdfplumber
    # --------------------------

    if len(text.strip()) < 200:

        text = ""

        try:

            with pdfplumber.open(filepath) as pdf:

                for page in pdf.pages:

                    page_text = page.extract_text()

                    if page_text:
                        text += page_text

        except Exception:

            pass

    # --------------------------
    # 3. OCR (EasyOCR)
    # --------------------------

    if len(text.strip()) < 200:

        try:

            images = convert_from_path(
                filepath,
                poppler_path=POPPLER_PATH
            )

            text = ""

            for image in images:

                result = reader.readtext(
                    np.array(image),
                    detail=0
                )

                text += " ".join(result) + "\n"

        except Exception:

            pass

    text_lower = text.lower()
    # --------------------------
    # Name Detection
    # --------------------------

    lines = text.split("\n")

    name = "Not Found"
    print(lines[:10]) 
    for line in lines[:10]:
        line = line.strip()
        if (
            len(line) > 2
            and 2 <= len(line.split()) <= 4
            and not any(ch.isdigit() for ch in line)
            and "@" not in line
            and "resume" not in line.lower()
            and "curriculum" not in line.lower()
            and "linkedin" not in line.lower()
            and "github" not in line.lower()
            and "email" not in line.lower()
            and "phone" not in line.lower()
            and "http" not in line.lower()
            and "www" not in line.lower()
        ):
            name = line.title()
            break

    # --------------------------
    # Email
    # --------------------------
    print("\nFIRST 500 CHARACTERS:\n")
    print(text[:500])
    print("\n---------------------\n")
    email_match = re.search(
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
    text)

    email = email_match.group() if email_match else "Not Found"

    # --------------------------
    # Phone
    # --------------------------

    phone_match = re.search(
        r'(\+91[\-\s]?)?[6-9]\d{9}',
        text
    )

    phone = phone_match.group() if phone_match else "Not Found"
        # --------------------------
    # LinkedIn
    # --------------------------

    linkedin_match = re.search(
        r'linkedin\.com\/in\/[A-Za-z0-9\-_]+',
        text_lower
    )

    linkedin = linkedin_match.group() if linkedin_match else "Not Found"

    # --------------------------
    # GitHub
    # --------------------------

    github_match = re.search(
        r'github\.com\/[A-Za-z0-9\-_]+',
        text_lower
    )

    github = github_match.group() if github_match else "Not Found"

    # --------------------------
    # Skills
    # --------------------------

    found_skills = []

    for skill in skills_list:
        if skill.lower() in text_lower and skill not in found_skills:
            found_skills.append(skill)

    missing_skills = [
        skill for skill in skills_list
        if skill not in found_skills
    ]

    print("=" * 60)
    print("Extracted Resume Text:\n")
    print(text[:1500])
    print("=" * 60)
    print("Characters extracted:", len(text))
  

    return {
        "text": text,
        "name": name,
        "email": email,
        "phone": phone,
        "linkedin": linkedin,
        "github": github,
        "found_skills": found_skills,
        "missing_skills": missing_skills
    }