import sys
import os

sys.path.append(os.getcwd())

# Force fallback (STRICT whitelist) testing
import app
app.USE_AI_EXTRACTION = False 

from app import analyze_resume_content, generator

# Resume content transcribed from User's Image (Vinoth S)
user_resume_text = """
Vinoth S
+91 9025023396 | vinothsanthoshkumar4@gmail.com | Linkedin.com/Vinoth S

Education:
Bachelor of Computer Science and Engineering.
Roever Engineering College, Perambalur. 2022-2026 CGPA:8.2%

High Secondary leaving:
Government Higher Secondary School, Perambalur. 2021-2022 CGPA: 7.9%

Secondary School of leaving:
Government Higher Secondary School, Perambalur. 2019-2020 CGPA: 7.6%

Internship Experiences :
Web Development
Company: Hitakey Tech Solutions Pvt.Ltd, Trichy Duration : 15 Days

Project :
Student lab attendance management system :
Designed and developed a web-based application to lab attendance tracking and
management And Implemented features for student attendance
Technologies : HTML,CSS,JavaScript
"""

print("==================================================")
print("1. INPUT RESUME TEXT (User Upload)")
print("==================================================")
print(user_resume_text.strip())

print("\n==================================================")
print("2. EXTRACTED SKILLS (Strict Mode)")
print("==================================================")
analysis = analyze_resume_content(user_resume_text)
skills = analysis['skills']
print(f"Detected: {skills}")

print("\n==================================================")
print("3. GENERATED ASSESSMENT QUESTIONS")
print("==================================================")
for s in skills:
    qs = generator.generate(s, count=1)
    if qs:
        print(f"Skill: {s.upper()} -> Question: {qs[0]['text']}")
    else:
        print(f"Skill: {s.upper()} -> (No specific questions in DB, skipped)")
