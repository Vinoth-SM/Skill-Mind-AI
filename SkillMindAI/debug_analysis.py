import sys
import os
import json

# Add app.py directory to path
sys.path.append(os.getcwd())

import app
app.USE_AI_EXTRACTION = False 

from app import analyze_resume_content

sample_text = """
JOHN DOE
john.doe@example.com
PYTHON, JAVA, REACT, AWS, SQL
"""

try:
    print("Testing analyze_resume_content...")
    result = analyze_resume_content(sample_text)
    print("Success!")
    print(json.dumps(result, indent=2))
except Exception as e:
    print(f"FAILED: {e}")
    import traceback
    traceback.print_exc()
