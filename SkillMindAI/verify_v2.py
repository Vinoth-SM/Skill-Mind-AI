# -*- coding: utf-8 -*-
import sys
import os

# Add app.py directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(current_dir)

# Force fallback by setting global if possible
import app
app.USE_AI_EXTRACTION = False 

from app import analyze_resume_content

sample_resume_noise = """
JOHN DOE
Project Manager 

Summary
Senior Leader with 10 years of experience in Agile Management and Team Building.
Excellent Communication, Leadership, and Strategic Planning skills.
Responsible for delivering Software Solutions and Applications.
Proficient in Microsoft Word, Excel, and Jira.

Technical:
Sometimes I write Python scripts and use SQL.
I have seen AWS and Kubernetes diagrams.
"""

print("--------------------------------------------------")
print("TEST 1: Noise Filtering (Strict Mode)")
print("--------------------------------------------------")
result1 = analyze_resume_content(sample_resume_noise)
print("Skills found:", result1['skills'])

banned = ['agile', 'leader', 'communication', 'management', 'application', 'solution', 'software', 'word', 'excel']
found_banned = [w for w in banned if w in result1['skills']]

if found_banned:
    print("FAILED: Found banned terms:", found_banned)
else:
    print("PASSED: Zero banned terms found.")

valid = ['python', 'sql', 'aws', 'kubernetes']
missing = [v for v in valid if v not in result1['skills']]

if missing:
    print("FAILED: Missing valid tech:", missing)
else:
    print("PASSED: Found all valid tech.")
