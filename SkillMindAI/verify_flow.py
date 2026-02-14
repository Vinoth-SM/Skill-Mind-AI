import sys
import os

# Add app.py directory to path
sys.path.append(os.getcwd())

# Mock AI extraction to force fallback (STRICT whitelist) testing
# or we can test the AI prompt if we had the key, but fallback is the safest deterministic test for "strictness"
import app
app.USE_AI_EXTRACTION = False 

from app import analyze_resume_content, generator

# Sample Resume Text with NOISE
sample_resume = """
ALEX DEVELOPER
Summary:
Enthusiastic Team Player and Leader with expertise in Agile methodologies and Scrum.
Great Communication skills and time management.

Technical Skills:
I have built applications using Python and Django.
I am learning React and Docker.
I use Jira for project management and Excel for reports.
"""

print("==================================================")
print("1. INPUT RESUME TEXT (Snippet)")
print("==================================================")
print(sample_resume.strip())

print("\n==================================================")
print("2. EXTRACTED SKILLS (Strict Mode)")
print("==================================================")
# This should filter out 'Agile', 'Scrum', 'Leader', 'Communication', 'Jira', 'Excel'
# Should keep: 'Python', 'Django', 'React', 'Docker'
analysis = analyze_resume_content(sample_resume)
skills = analysis['skills']
print(f"Detected: {skills}")

print("\n==================================================")
print("3. GENERATED ASSESSMENT QUESTIONS")
print("==================================================")
# Should only generate questions for the valid technical skills
all_questions = []
for s in skills:
    qs = generator.generate(s, count=1)
    if qs:
        print(f"Skill: {s.upper()} -> Question: {qs[0]['text']}")
        all_questions.extend(qs)
    else:
        print(f"Skill: {s.upper()} -> (No specific questions in DB, skipped)")

print("\n==================================================")
print("VERIFICATION RESULT")
print("==================================================")
non_tech = ['agile', 'scrum', 'leader', 'communication', 'jira', 'excel']
found_bad = [x for x in skills if x in non_tech]

if not found_bad and len(skills) > 0:
    print("SUCCESS: Only technical skills extracted and used.")
else:
    print(f"FAILURE: Found non-technical items: {found_bad} or no skills found.")
