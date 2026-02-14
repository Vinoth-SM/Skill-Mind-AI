import sys
import os

# Add app.py directory to path
sys.path.append(os.getcwd())

# Mock AI extraction to be False to force fallback logic testing
import app
app.USE_AI_EXTRACTION = False 

from app import analyze_resume_content

# Sample Resume Text (Mock)
sample_resume_1 = """
JOHN DOE
Software Engineer
john.doe@example.com | 123-456-7890

SUMMARY
Experienced developer responsible for building scalable web applications. Strong communication and leadership skills.

TECHNICAL SKILLS
Languages: Python, Java, C++, TypeScript, Go
Web: React, Django, Flask, HTML5, CSS3
Databases: PostgreSQL, MongoDB, Redis
Tools: Docker, Kubernetes, Git, AWS

EXPERIENCE
Tech Solutions Inc.
Senior Developer
- Developed microservices using Spring Boot and Java.
- Implemented REST APIs and integrated with frontend using React.
- Managed a team of 5 developers and improved teamwork.
- Utilized AWS for cloud deployment (EC2, S3).
- Worked with Agile/Scrum methodologies.

EDUCATION
Bachelor of Science in Computer Science
University of Technology
"""

print("--------------------------------------------------")
print("TEST 1: Standard Technical Resume")
print("--------------------------------------------------")
result1 = analyze_resume_content(sample_resume_1)
print(f"Extracted Skills: {result1['skills']}")

expected_tech = ['python', 'java', 'c++', 'typescript', 'go', 'react', 'django', 'flask', 'html5', 'css3', 'postgresql', 'mongodb', 'redis', 'docker', 'kubernetes', 'git', 'aws', 'spring boot', 'rest api', 'agile', 'scrum']

missing = []
for tech in expected_tech:
    found = False
    for extracted in result1['skills']:
        if tech in extracted or extracted in tech:
            found = True
            break
    if not found:
        missing.append(tech)

print(f"Missing (Approx): {missing}")

noise_words = ['communication', 'leadership', 'team', 'developed', 'implemented', 'bachelor', 'university']
found_noise = [w for w in noise_words if any(w in s for s in result1['skills'])]
print(f"Found Noise (Should be empty): {found_noise}")


print("\n--------------------------------------------------")
print("TEST 2: No Explicit Skills Section (Paragraph)")
print("--------------------------------------------------")
sample_resume_2 = """
JANE SMITH
Data Scientist

I have 5 years of experience in data analysis (Pandas, NumPy). Expert in Machine Learning using Scikit-Learn and TensorFlow.
Proficient in Python and R for statistical modeling. experience with SQL databases and visualization tools like Tableau.
Good problem solving skills and time management.
"""
result2 = analyze_resume_content(sample_resume_2)
print(f"Extracted Skills: {result2['skills']}")

expected_tech_2 = ['pandas', 'numpy', 'scikit-learn', 'tensorflow', 'python', 'r', 'sql', 'tableau']
missing_2 = []
for tech in expected_tech_2:
    if tech not in result2['skills']:
        missing_2.append(tech)
print(f"Missing (Approx): {missing_2}")


print("\n--------------------------------------------------")
print("TEST 3: Noise Filtering")
print("--------------------------------------------------")
sample_resume_3 = """
Valid Tech: Python, Java.
Noise: Responsible, Communication, Teamwork, Leadership, Bachelor, Degree, University, College, Excellent, Strategic.
"""
result3 = analyze_resume_content(sample_resume_3)
print(f"Extracted Skills: {result3['skills']}")
if any("communication" in s for s in result3['skills']):
    print("FAILED: Soft skills extracted.")
else:
    print("PASSED: Soft skills filtered.")
