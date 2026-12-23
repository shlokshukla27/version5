def calculate_ats_score(found_skills, name, email, phone, text):

    score = 0

    # Skills
    score += min(len(found_skills) * 5, 40)

    # Name
    if name != "Not Found":
        score += 10

    # Email
    if email != "Not Found":
        score += 10

    # Phone
    if phone != "Not Found":
        score += 10

    # Resume Length
    if len(text) > 800:
        score += 10

    if len(text) > 1500:
        score += 10

    # Sections
    text = text.lower()

    sections = [
        "education",
        "experience",
        "project",
        "skills",
        "certification"
    ]

    for section in sections:
        if section in text:
            score += 2

    return min(score, 100)