from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

def generate_pdf(filename, name, email, phone, score, skills, missing_skills):

    pdf = SimpleDocTemplate(filename)

    styles = getSampleStyleSheet()

    content = []

    content.append(Paragraph("AI Resume Analysis Report", styles['Title']))
    content.append(Spacer(1, 12))

    content.append(Paragraph(f"Name: {name}", styles['Normal']))
    content.append(Paragraph(f"Email: {email}", styles['Normal']))
    content.append(Paragraph(f"Phone: {phone}", styles['Normal']))
    content.append(Paragraph(f"ATS Score: {score}%", styles['Normal']))

    content.append(Spacer(1, 12))

    content.append(Paragraph("Detected Skills", styles['Heading2']))

    for skill in skills:
        content.append(Paragraph(skill, styles['Normal']))

    content.append(Spacer(1, 12))

    content.append(Paragraph("Recommended Skills", styles['Heading2']))

    for skill in missing_skills:
        content.append(Paragraph(skill, styles['Normal']))

    pdf.build(content)