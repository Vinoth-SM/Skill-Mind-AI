import re
import random
import json
import os
from flask import Flask, request, jsonify, render_template, session, redirect, url_for
from pypdf import PdfReader
from dotenv import load_dotenv
from openai import OpenAI

# ... (imports)

app = Flask(__name__)
app.secret_key = 'super_secret_key_for_demo' # Change in production


# Load environment variables
load_dotenv()

# Initialize OpenAI client
try:
    openai_client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
    USE_AI_EXTRACTION = True
except Exception as e:
    openai_client = None
    USE_AI_EXTRACTION = False

# Mock Database for Users
USERS_DB = {
    "john.doe@example.com": {
        "password": "password123",
        "name": "John Doe",
        "history": [
            {
                "score": 8.5,
                "status": "Hired",
                "date": "2026-02-10 14:30",
                "tech_avg": 9.0,
                "code_score": 8,
                "behavioral": 8.5
            }
        ]
    },
    "jane.smith@example.com": {
        "password": "password123",
        "name": "Jane Smith",
        "history": [
            {
                "score": 5.2,
                "status": "Needs Improvement",
                "date": "2026-02-11 09:15",
                "tech_avg": 4.5,
                "code_score": 6,
                "behavioral": 5.1
            }
        ]
    },
    "alex.jones@example.com": {
        "password": "password123",
        "name": "Alex Jones",
        "history": []
    }
}

# -----------------------------
# 1. Resume Extraction
# -----------------------------

# Categorized Technical Skills DB
TECHNICAL_SKILLS_DB = {
    "Programming Languages": [
        "python", "java", "javascript", "typescript", "c", "c++", "c#", "ruby", "go", "golang", "rust", "php", "swift", "kotlin", "scala", "r", "matlab", "dart", "shell", "bash", "powershell", "perl", "lua", "haskell", "assembly", "vba"
    ],
    "Web Development": [
        "react", "react.js", "angular", "angularjs", "vue", "vue.js", "node", "node.js", "express", "express.js", "django", "flask", "fastapi", "spring", "spring boot", "laravel", "rails", "ruby on rails", "jquery", "bootstrap", "tailwind", "tailwind css", "html", "html5", "css", "css3", "sass", "less", "asp.net", ".net", "next.js", "nuxt.js", "svelte", "backbone.js", "ember.js", "symfony", "struts"
    ],
    "Databases": [
        "sql", "mysql", "postgresql", "postgres", "mongodb", "sqlite", "oracle", "sql server", "mssql", "redis", "elasticsearch", "cassandra", "dynamodb", "firebase", "mariadb", "neo4j", "couchdb", "realm", "hive"
    ],
    "Cloud & DevOps": [
        "aws", "amazon web services", "azure", "gcp", "google cloud", "docker", "kubernetes", "k8s", "jenkins", "circleci", "gitlab ci", "travis ci", "terraform", "ansible", "chef", "puppet", "linux", "unix", "ubuntu", "centos", "debian", "nginx", "apache", "kafka", "rabbitmq", "splunk", "prometheus", "grafana", "nagios", "openshift", "heroku", "digitalocean", "git", "github", "gitlab", "bitbucket"
    ],
    "Mobile Development": [
        "android", "ios", "flutter", "react native", "ionic", "xamarin", "unity", "unreal engine"
    ],
    "Data Science & AI": [
        "tensorflow", "pytorch", "keras", "scikit-learn", "sklearn", "pandas", "numpy", "matplotlib", "seaborn", "opencv", "nltk", "spacy", "hadoop", "spark", "spark ml", "airflow", "tableau", "power bi", "looker", "jupyter"
    ],
    "Other Tools": [
        "postman", "swagger", "graphql", "rest api", "soap", "json", "xml", "maven", "gradle", "npm", "yarn", "pip", "webpack", "babel", "virtualenv", "conda", "vscode", "intellij", "eclipse", "xcode", "android studio", "algorithms", "data structures"
    ]
}

# Flat list for quick lookup
ALL_TECHNICAL_SKILLS = {item for sublist in TECHNICAL_SKILLS_DB.values() for item in sublist}

def extract_skills_with_ai(resume_text):
    """Use OpenAI to intelligently extract technical skills from resume."""
    if not USE_AI_EXTRACTION or not openai_client:
        return None
    
    try:
        response = openai_client.chat.completions.create(
            model="gpt-4o-mini",  # Cost-effective model
            messages=[
                {
                    "role": "system",
                    "content": "You are a strict technical recruiter. Extract ONLY hard technical skills (Programming Languages, Frameworks, Databases, Cloud Tools, Libraries). \n\nSTRICT RULES:\n1. Output ONLY a JSON array of strings.\n2. REMOVE all soft skills (e.g., 'Leadership', 'Agile', 'Scrum', 'Management').\n3. REMOVE general terms (e.g., 'Software Engineer', 'Developer', 'Coding').\n4. REMOVE tools that are not strictly development/infra (e.g., 'Jira', 'Excel', 'Word').\n5. Normalize names (e.g., 'ReactJS' -> 'React')."
                },
                {
                    "role": "user",
                    "content": f"Extract the hard technical skills from this resume content:\n\n{resume_text[:3000]}"
                }
            ],
            temperature=0.0, # Deterministic
            max_tokens=200
        )
        
        skills_text = response.choices[0].message.content.strip()
        
        # Clean up Markdown formatting if present
        if "```json" in skills_text:
            skills_text = skills_text.split("```json")[1].split("```")[0].strip()
        elif "```" in skills_text:
            skills_text = skills_text.split("```")[1].split("```")[0].strip()

        if skills_text.startswith('['):
            skills = json.loads(skills_text)
            
            # --- CRITICAL STRICT FILTERING ---
            # Even if AI output is good, we ONLY accept skills that are in our whitelist + general clean strings
            # But the user asked for strict "relevent technical skills only".
            # To be 100% safe, we filter AI output against our robust DB.
            # If the DB is missing something, we might drop valid skills, but this guarantees NO noise.
            
            validated_skills = []
            for s in skills:
                if not isinstance(s, str): continue
                norm = s.lower().strip()
                if norm in ALL_TECHNICAL_SKILLS:
                    validated_skills.append(s)
            
            return validated_skills[:20]
        else:
            return None
            
    except Exception as e:
        print(f"AI extraction error: {e}")
        return None

def extract_text_from_pdf(file_stream):
    try:
        reader = PdfReader(file_stream)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text
    except Exception as e:
        print(f"Error reading PDF: {e}")
        return ""

def analyze_resume_content(text):
    data = {
        "name": "Candidate",
        "email": "Not Found",
        "phone": "Not Found",
        "skills": []
    }
    
    lines = [l.strip() for l in text.split('\n') if l.strip()]
    if lines:
        for line in lines[:5]:
            if len(line.split()) < 4 and line[0].isupper():
                data["name"] = line
                break
    
    email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
    if email_match:
        data["email"] = email_match.group(0)
        
    phone_match = re.search(r'(\+\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', text)
    if phone_match:
        data["phone"] = phone_match.group(0)

    # 1. AI Extraction (Primary source of truth)
    ai_skills_list = extract_skills_with_ai(text)
    
    extracted_skills_list = []
    if ai_skills_list:
        extracted_skills_list = ai_skills_list
    else:
        # Fallback Strict matching
        found = set()
        lower_text = text.lower()
        for tech in ALL_TECHNICAL_SKILLS:
            pattern = r'\b' + re.escape(tech) + r'\b'
            if re.search(pattern, lower_text):
                found.add(tech)
        extracted_skills_list = list(found)

    # 2. Categorize and structure
    categorized = {}
    for skill in extracted_skills_list:
        norm = skill.lower().strip()
        found_cat = "Other Tools"
        for cat, skills in TECHNICAL_SKILLS_DB.items():
            if norm in skills:
                found_cat = cat
                break
        
        if found_cat not in categorized:
            categorized[found_cat] = []
        categorized[found_cat].append(skill.title() if len(skill) > 3 else skill.upper())

    data["skills"] = extracted_skills_list[:20]
    data["categorized_skills"] = categorized
    
    # Mocking levels for UI display as requested by image
    total = len(extracted_skills_list)
    data["summary"] = {
        "total": total,
        "advanced": int(total * 0.2),
        "intermediate": int(total * 0.5),
        "beginner": total - int(total * 0.2) - int(total * 0.5)
    }
    
    return data

# -----------------------------
# 2. Dynamic Question Generator with MCQ Support
# -----------------------------
class QuestionGenerator:
    def __init__(self):
        # Comprehensive MCQ Database with correct answers
        self.mcq_database = {
            "python": [
                {
                    "text": "What is the primary purpose of Python's GIL (Global Interpreter Lock)?",
                    "options": [
                        "To enable parallel processing across multiple CPU cores",
                        "To prevent race conditions in memory management",
                        "To improve code execution speed",
                        "To manage garbage collection automatically"
                    ],
                    "correct_index": 1,
                    "explanation": "The GIL prevents multiple threads from executing Python bytecode simultaneously, ensuring thread-safe memory management.",
                    "topic": "Python - GIL"
                },
                {
                    "text": "What does a Python decorator do?",
                    "options": [
                        "Adds comments to functions",
                        "Modifies or extends the behavior of functions or methods",
                        "Deletes unused functions",
                        "Compiles Python code to C"
                    ],
                    "correct_index": 1,
                    "explanation": "Decorators are a design pattern that allows you to modify the behavior of a function or class without permanently modifying it.",
                    "topic": "Python - Decorators"
                },
                {
                    "text": "What is the key advantage of using generators in Python?",
                    "options": [
                        "They execute code faster than regular functions",
                        "They are memory-efficient for large datasets",
                        "They automatically parallelize operations",
                        "They prevent syntax errors"
                    ],
                    "correct_index": 1,
                    "explanation": "Generators use 'yield' to produce values on-demand, making them memory-efficient for processing large datasets without loading everything into memory.",
                    "topic": "Python - Generators"
                },
                {
                    "text": "What is a lambda function in Python?",
                    "options": [
                        "A function that runs in parallel",
                        "An anonymous inline function defined with 'lambda' keyword",
                        "A function that handles exceptions",
                        "A function that only works with lists"
                    ],
                    "correct_index": 1,
                    "explanation": "Lambda functions are small anonymous functions defined using the 'lambda' keyword, typically used for short, simple operations.",
                    "topic": "Python - Lambda"
                },
                {
                    "text": "What data structure does a Python dictionary use internally?",
                    "options": [
                        "Binary tree",
                        "Hash table",
                        "Linked list",
                        "Array"
                    ],
                    "correct_index": 1,
                    "explanation": "Python dictionaries use hash tables internally, providing O(1) average-case lookup time for key-value pairs.",
                    "topic": "Python - Dictionary"
                },
                {
                    "text": "What is list comprehension in Python?",
                    "options": [
                        "A way to compress lists to save memory",
                        "A concise way to create lists using a single line of code",
                        "A method to sort lists automatically",
                        "A debugging tool for lists"
                    ],
                    "correct_index": 1,
                    "explanation": "List comprehension provides a concise syntax to create new lists by applying an expression to each item in an iterable.",
                    "topic": "Python - List Comprehension"
                }
            ],
            "java": [
                {
                    "text": "What is the JVM (Java Virtual Machine)?",
                    "options": [
                        "A code editor for Java",
                        "An execution environment that runs Java bytecode",
                        "A compiler that converts Java to machine code",
                        "A debugging tool"
                    ],
                    "correct_index": 1,
                    "explanation": "The JVM is a virtual machine that executes Java bytecode, enabling platform independence ('write once, run anywhere').",
                    "topic": "Java - JVM"
                },
                {
                    "text": "What is the purpose of garbage collection in Java?",
                    "options": [
                        "To delete unused code files",
                        "To automatically reclaim memory from unused objects",
                        "To remove syntax errors",
                        "To optimize code performance"
                    ],
                    "correct_index": 1,
                    "explanation": "Garbage collection automatically identifies and frees memory occupied by objects that are no longer referenced, preventing memory leaks.",
                    "topic": "Java - Garbage Collection"
                },
                {
                    "text": "What is an interface in Java?",
                    "options": [
                        "A graphical user interface component",
                        "A contract that defines methods a class must implement",
                        "A type of variable",
                        "A debugging interface"
                    ],
                    "correct_index": 1,
                    "explanation": "An interface defines a contract of methods that implementing classes must provide, enabling abstraction and multiple inheritance.",
                    "topic": "Java - Interface"
                },
                {
                    "text": "What is polymorphism in Java?",
                    "options": [
                        "The ability to create multiple classes",
                        "The ability of objects to take multiple forms",
                        "A way to encrypt data",
                        "A memory management technique"
                    ],
                    "correct_index": 1,
                    "explanation": "Polymorphism allows objects to be treated as instances of their parent class, enabling method overriding and overloading.",
                    "topic": "Java - Polymorphism"
                },
                {
                    "text": "What is a HashMap in Java?",
                    "options": [
                        "A sorted collection of elements",
                        "A key-value pair data structure using hashing",
                        "A type of array",
                        "A thread-safe list"
                    ],
                    "correct_index": 1,
                    "explanation": "HashMap stores key-value pairs using a hash table, providing fast O(1) average-case retrieval.",
                    "topic": "Java - HashMap"
                }
            ],
            "javascript": [
                {
                    "text": "What is the JavaScript event loop?",
                    "options": [
                        "A loop that repeats code execution",
                        "A mechanism that handles asynchronous operations using a call stack and callback queue",
                        "A debugging tool",
                        "A type of for loop"
                    ],
                    "correct_index": 1,
                    "explanation": "The event loop continuously checks the call stack and callback queue, executing callbacks when the stack is empty.",
                    "topic": "JavaScript - Event Loop"
                },
                {
                    "text": "What is a closure in JavaScript?",
                    "options": [
                        "A way to close browser windows",
                        "A function that has access to variables from its outer scope",
                        "A method to end program execution",
                        "A type of loop"
                    ],
                    "correct_index": 1,
                    "explanation": "A closure is created when an inner function has access to variables in its outer (enclosing) function's scope, even after the outer function has returned.",
                    "topic": "JavaScript - Closure"
                },
                {
                    "text": "What does a JavaScript Promise represent?",
                    "options": [
                        "A guaranteed result",
                        "An eventual completion or failure of an asynchronous operation",
                        "A type of variable",
                        "A synchronous function call"
                    ],
                    "correct_index": 1,
                    "explanation": "A Promise represents a value that may be available now, in the future, or never, with methods like .then() and .catch() for handling results.",
                    "topic": "JavaScript - Promise"
                },
                {
                    "text": "What does the 'this' keyword refer to in JavaScript?",
                    "options": [
                        "The current file",
                        "The context in which a function is executed",
                        "The previous function",
                        "The global window object always"
                    ],
                    "correct_index": 1,
                    "explanation": "'this' refers to the object that is executing the current function, and its value depends on how the function is called.",
                    "topic": "JavaScript - this keyword"
                },
                {
                    "text": "What is the main difference between arrow functions and regular functions?",
                    "options": [
                        "Arrow functions are faster",
                        "Arrow functions don't have their own 'this' binding",
                        "Arrow functions can't take parameters",
                        "Arrow functions are only for arrays"
                    ],
                    "correct_index": 1,
                    "explanation": "Arrow functions inherit 'this' from their enclosing scope, unlike regular functions which have their own 'this' binding.",
                    "topic": "JavaScript - Arrow Functions"
                }
            ],
            "sql": [
                {
                    "text": "What is database normalization?",
                    "options": [
                        "Making all data uppercase",
                        "Organizing data to reduce redundancy and improve integrity",
                        "Encrypting database contents",
                        "Backing up the database"
                    ],
                    "correct_index": 1,
                    "explanation": "Normalization is the process of organizing database tables to minimize redundancy and dependency by dividing large tables into smaller ones.",
                    "topic": "SQL - Normalization"
                },
                {
                    "text": "What is the purpose of an index in a database?",
                    "options": [
                        "To count the number of rows",
                        "To speed up data retrieval operations",
                        "To delete duplicate records",
                        "To encrypt data"
                    ],
                    "correct_index": 1,
                    "explanation": "Indexes create a data structure (typically a B-tree) that allows the database to find rows faster without scanning the entire table.",
                    "topic": "SQL - Index"
                },
                {
                    "text": "What does a LEFT JOIN return?",
                    "options": [
                        "Only matching rows from both tables",
                        "All rows from the left table and matching rows from the right table",
                        "Only rows from the right table",
                        "No rows if there's no match"
                    ],
                    "correct_index": 1,
                    "explanation": "LEFT JOIN returns all records from the left table and matched records from the right table. Unmatched right-side records appear as NULL.",
                    "topic": "SQL - LEFT JOIN"
                },
                {
                    "text": "What is a primary key?",
                    "options": [
                        "The first column in a table",
                        "A unique identifier for each record in a table",
                        "A password for the database",
                        "The most important data field"
                    ],
                    "correct_index": 1,
                    "explanation": "A primary key uniquely identifies each record in a table and cannot contain NULL values.",
                    "topic": "SQL - Primary Key"
                },
                {
                    "text": "What is a database transaction?",
                    "options": [
                        "A financial payment record",
                        "A sequence of operations performed as a single logical unit of work",
                        "A type of table",
                        "A backup operation"
                    ],
                    "correct_index": 1,
                    "explanation": "A transaction is a unit of work that follows ACID properties (Atomicity, Consistency, Isolation, Durability) and can be committed or rolled back.",
                    "topic": "SQL - Transaction"
                }
            ],
            "react": [
                {
                    "text": "What is the Virtual DOM in React?",
                    "options": [
                        "A backup copy of the DOM",
                        "A lightweight JavaScript representation of the actual DOM",
                        "A debugging tool",
                        "A type of component"
                    ],
                    "correct_index": 1,
                    "explanation": "The Virtual DOM is a programming concept where a virtual representation of the UI is kept in memory and synced with the real DOM through reconciliation.",
                    "topic": "React - Virtual DOM"
                },
                {
                    "text": "What are React Hooks?",
                    "options": [
                        "Functions to connect to databases",
                        "Functions that let you use state and lifecycle features in functional components",
                        "Event handlers",
                        "CSS styling tools"
                    ],
                    "correct_index": 1,
                    "explanation": "Hooks like useState and useEffect allow functional components to manage state and side effects without writing class components.",
                    "topic": "React - Hooks"
                },
                {
                    "text": "What are props in React?",
                    "options": [
                        "CSS properties",
                        "Arguments passed to components to pass data from parent to child",
                        "State variables",
                        "HTML attributes"
                    ],
                    "correct_index": 1,
                    "explanation": "Props (properties) are read-only data passed from parent to child components, enabling component reusability and data flow.",
                    "topic": "React - Props"
                },
                {
                    "text": "What is the purpose of useState hook?",
                    "options": [
                        "To fetch data from APIs",
                        "To add state management to functional components",
                        "To style components",
                        "To handle routing"
                    ],
                    "correct_index": 1,
                    "explanation": "useState is a Hook that lets you add React state to functional components, returning the current state and a function to update it.",
                    "topic": "React - useState"
                }
            ],
            "html": [
                {
                    "text": "What is semantic HTML?",
                    "options": [
                        "HTML with inline styles",
                        "HTML that uses tags that clearly describe their meaning",
                        "Encrypted HTML",
                        "Compressed HTML"
                    ],
                    "correct_index": 1,
                    "explanation": "Semantic HTML uses tags like <article>, <nav>, <header> that clearly describe their purpose, improving accessibility and SEO.",
                    "topic": "HTML - Semantic HTML"
                },
                {
                    "text": "What is the HTML5 Canvas API used for?",
                    "options": [
                        "Creating forms",
                        "Drawing graphics and animations using JavaScript",
                        "Storing data locally",
                        "Playing videos"
                    ],
                    "correct_index": 1,
                    "explanation": "The Canvas API provides a means for drawing 2D graphics via JavaScript, enabling dynamic, scriptable rendering of shapes and images.",
                    "topic": "HTML - Canvas API"
                },
                {
                    "text": "What is localStorage in HTML5?",
                    "options": [
                        "A server-side database",
                        "A client-side storage mechanism to save data in the browser",
                        "A cloud storage service",
                        "A caching mechanism"
                    ],
                    "correct_index": 1,
                    "explanation": "localStorage allows web applications to store data locally in the browser with no expiration time, persisting even after the browser is closed.",
                    "topic": "HTML - localStorage"
                }
            ],
            "css": [
                {
                    "text": "What is CSS Flexbox?",
                    "options": [
                        "A flexible font system",
                        "A layout model for arranging items in rows or columns",
                        "A color scheme",
                        "A JavaScript library"
                    ],
                    "correct_index": 1,
                    "explanation": "Flexbox is a one-dimensional layout method for arranging items in rows or columns, with properties like justify-content and align-items.",
                    "topic": "CSS - Flexbox"
                },
                {
                    "text": "What is CSS Grid?",
                    "options": [
                        "A background pattern",
                        "A two-dimensional layout system for rows and columns",
                        "A border style",
                        "A font family"
                    ],
                    "correct_index": 1,
                    "explanation": "CSS Grid is a powerful layout system that allows you to create complex two-dimensional layouts with rows and columns.",
                    "topic": "CSS - Grid"
                },
                {
                    "text": "What is the CSS box model?",
                    "options": [
                        "A 3D rendering technique",
                        "A model describing the space around elements (content, padding, border, margin)",
                        "A container element",
                        "A shadow effect"
                    ],
                    "correct_index": 1,
                    "explanation": "The box model describes how the content, padding, border, and margin of an element determine its total size and spacing.",
                    "topic": "CSS - Box Model"
                }
            ]
        }

    def generate(self, skill, count=1):
        """Generate MCQ questions for a given skill."""
        skill_lower = skill.lower()
        
        # 1. Try AI Generation first if enabled
        if USE_AI_EXTRACTION and openai_client:
            try:
                prompt = (
                    f"Generate {count} unique multiple-choice questions for the technical skill: {skill}. "
                    "Each question must have 4 options, a correct_index (0-3), and a brief explanation. "
                    "Return ONLY a JSON object with a 'questions' key containing a list of objects with "
                    "'question', 'options', 'correct_index', 'explanation', and 'topic'."
                )
                
                response = openai_client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": "You are a senior technical interviewer. Return ONLY JSON."},
                        {"role": "user", "content": prompt}
                    ],
                    response_format={ "type": "json_object" }
                )
                result = json.loads(response.choices[0].message.content)
                if "questions" in result:
                    return result["questions"][:count]
            except Exception as e:
                print(f"MCQ AI Error for {skill}: {e}")
                # Fallback to DB

        # 2. Database Lookup / Fallback
        # Find matching skill in database
        if skill_lower not in self.mcq_database:
            # Try partial matching for variations like "react.js" -> "react"
            for key in self.mcq_database.keys():
                if key in skill_lower or skill_lower in key:
                    skill_lower = key
                    break
            else:
                # No matching skill found
                return []
        
        questions = self.mcq_database[skill_lower]
        
        # Randomly select questions without replacement
        if len(questions) <= count:
            return questions.copy()
        else:
            return random.sample(questions, count)



generator = QuestionGenerator()

HR_DB = [
    {"q": "Tell me about a challenge you overcame.", "k": ["problem", "solution", "result", "team", "learn"]},
    {"q": "Where do you see yourself in 5 years?", "k": ["grow", "lead", "senior", "skill", "company"]},
    {"q": "Why do you want to join us?", "k": ["culture", "mission", "fit", "contribute", "goal"]},
    {"q": "Describe your ideal work environment.", "k": ["collaborate", "support", "challenge", "open", "grow"]},
    {"q": "How do you handle conflict in a team?", "k": ["listen", "empathy", "neutral", "solve", "professional"]},
    {"q": "What is your greatest professional achievement?", "k": ["impact", "result", "action", "role", "success"]},
    {"q": "Describe a time you failed and how you handled it.", "k": ["mistake", "learn", "owner", "improve", "humble"]}
]

# -----------------------------
# 3. Code Assessment Generator
# -----------------------------
class CodeChallengeGenerator:
    def __init__(self):
        self.challenges = {
            "python": [
                {"title": "Reverse a String", "lang": "python", "desc": "Write a function `reverse_string(s)` that takes a string `s` and returns it reversed.", "template": "def reverse_string(s):\n    # Your code here\n    pass"},
                {"title": "FizzBuzz", "lang": "python", "desc": "Write a function `fizzbuzz(n)` that returns a list of numbers from 1 to n.", "template": "def fizzbuzz(n):\n    # Your code here\n    pass"},
                {"title": "Sum of Evens", "lang": "python", "desc": "Write a function `sum_evens(arr)` that returns the sum of even numbers in a list.", "template": "def sum_evens(arr):\n    # Your code here\n    pass"}
            ],
            "javascript": [
                {"title": "Filter Evens", "lang": "javascript", "desc": "Write a function `filterEvens(arr)` that returns only even numbers from array `arr`.", "template": "function filterEvens(arr) {\n    // Your code here\n}"},
                {"title": "Palindrome Check", "lang": "javascript", "desc": "Write a function `isPalindrome(str)` that returns true if `str` is a palindrome.", "template": "function isPalindrome(str) {\n    // Your code here\n}"},
                {"title": "Find Max", "lang": "javascript", "desc": "Find the maximum number in an array.", "template": "function findMax(arr) {\n    // Your code here\n}"}
            ],
            "java": [
                {"title": "Fibonacci", "lang": "java", "desc": "Return the nth Fibonacci number.", "template": "public class Solution {\n    public int fib(int n) {\n        // Your code here\n        return 0;\n    }\n}"}
            ],
            "cpp": [
                {"title": "Array Average", "lang": "cpp", "desc": "Calculate average of an array of integers.", "template": "double average(int arr[], int n) {\n    // Your code here\n    return 0.0;\n}"}
            ],
            "php": [
                {"title": "Array Merge", "lang": "php", "desc": "Merge two arrays into one.", "template": "function mergeArrays($arr1, $arr2) {\n    // Your code here\n}"}
            ]
        }
        self.default = {"title": "General Task", "lang": "python", "desc": "Write a function that returns the square of a number.", "template": "def solve(n):\n    pass"}

    def get_challenges(self, skills, count=5):
        # 1. AI Generation Path
        if USE_AI_EXTRACTION and openai_client:
            try:
                skill_context = ", ".join(skills) if skills else "General Programming"
                prompt = (
                    f"Generate {count} distinct coding challenges for a candidate with skills: {skill_context}. "
                    "Each challenge must be suitable for a technical interview. "
                    "Include a title, the programming language (e.g., 'python', 'javascript', 'java'), "
                    "a clear description of the task, and a starter code template. "
                    "Return ONLY a JSON object with a 'challenges' key containing a list of objects with "
                    "'title', 'lang', 'desc', and 'template'."
                )

                response = openai_client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": "You are a professional technical interviewer naming and describing coding tasks. Return ONLY JSON."},
                        {"role": "user", "content": prompt}
                    ],
                    response_format={ "type": "json_object" }
                )
                result = json.loads(response.choices[0].message.content)
                if "challenges" in result:
                    return result["challenges"][:count]
            except Exception as e:
                print(f"Code AI Generation Error: {e}")
                # Fallback on error

        # 2. Hardcoded / Fallback Path
        pool = []
        user_langs = [s.lower() for s in skills if s.lower() in self.challenges]
        
        # Add challenges from identified skills first
        for lang in user_langs:
            pool.extend(self.challenges[lang])
        
        # If pool too small, add from all available
        if len(pool) < count:
            for lang, tasks in self.challenges.items():
                if lang not in user_langs:
                    pool.extend(tasks)
        
        # Fallback if still empty
        if not pool:
            pool = [self.default] * count
            
        random.shuffle(pool)
        return pool[:count]

code_gen = CodeChallengeGenerator()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['POST'])
def register():
    data = request.json
    email = data.get('email')
    password = data.get('password')
    name = data.get('name')
    
    if not email or not password:
        return jsonify({"success": False, "message": "Email and password required"}), 400
    
    USERS_DB[email] = {"password": password, "name": name, "history": []}
    return jsonify({"success": True, "message": "Registration successful"})

@app.route('/login', methods=['POST'])
def login():
    data = request.json
    email = data.get('email')
    password = data.get('password')
    
    user = USERS_DB.get(email)
    if user and user['password'] == password:
        return jsonify({
            "success": True, 
            "name": user['name'],
            "history": user.get('history', [])
        })
    
    return jsonify({"success": False, "message": "Invalid email or password"}), 401

@app.route('/get_history', methods=['POST'])
def get_history():
    data = request.json
    email = data.get('email')
    user = USERS_DB.get(email)
    if user:
        return jsonify({"success": True, "history": user.get('history', [])})
    return jsonify({"success": False, "message": "User not found"}), 404

@app.route('/analyze_resume', methods=['POST'])
def analyze_resume():
    text = ""
    if 'resume_file' in request.files:
        file = request.files['resume_file']
        text = extract_text_from_pdf(file) if file.filename != '' else ""
    
    if not text:
        text = request.form.get("resume_text", "")
        
    data = analyze_resume_content(text)
    return jsonify(data)

@app.route('/generate_questions', methods=['POST'])
def generate_questions():
    skills = request.json.get("skills", [])
    email = request.json.get("email")
    all_questions = []
    
    for s in skills:
        qs = generator.generate(s, count=2)
        all_questions.extend(qs)
    
    if len(all_questions) < 3:
        all_questions.append({"text": "What is your favorite programming language and why?", "keywords": ["syntax", "fast", "easy"], "topic": "General Programming"})
        all_questions.append({"text": "Describe a difficult bug you fixed.", "keywords": ["debug", "error", "trace"], "topic": "Debugging"})
    
    random.shuffle(all_questions)
    
    return jsonify({"questions": all_questions[:5]})

@app.route('/generate_code_challenge', methods=['POST'])
def generate_code_challenge():
    try:
        data = request.get_json(silent=True) or {}
        skills = data.get("skills", [])
        challenges = code_gen.get_challenges(skills, count=5)
        return jsonify({"challenges": challenges})
    except Exception as e:
        print(f"Error: {e}")
        # Fallback challenge
        return jsonify({
            "challenges": [code_gen.default] * 5
        })

@app.route('/submit_code', methods=['POST'])
def submit_code():
    data = request.json or {}
    code = data.get("code", "")
    challenge_title = data.get("title", "Unknown Task")
    challenge_desc = data.get("desc", "")
    lang = data.get("lang", "python")

    if not openai_client:
        # Fallback basic evaluation
        score = 0
        if len(code) > 20: score += 5
        if "return" in code: score += 5
        return jsonify({"success": True, "score": min(10, score)})

    try:
        response = openai_client.chat.completions.create(
            model="gpt-4o",
            messages=[{
                "role": "system",
                "content": "You are a professional technical interviewer evaluating a coding challenge. Return ONLY a JSON object with 'score' (0-10) and 'feedback' (brief string)."
            }, {
                "role": "user",
                "content": f"Task: {challenge_title}\nDescription: {challenge_desc}\nLanguage: {lang}\nCandidate Code:\n{code}\n\nEvaluate for logic, syntax, and efficiency."
            }],
            response_format={ "type": "json_object" }
        )
        result = json.loads(response.choices[0].message.content)
        return jsonify({"success": True, "score": float(result.get("score", 0)), "feedback": result.get("feedback", "")})
    except Exception as e:
        print(f"AI Eval Error: {e}")
        return jsonify({"success": True, "score": 5, "feedback": "Manual review required due to system error."})

@app.route('/get_hr_questions', methods=['POST'])
def get_hr_questions():
    data = request.json or {}
    skills = data.get('skills', [])
    
    # 1. AI Generation path
    if USE_AI_EXTRACTION and openai_client:
        try:
            prompt = f"Generate 5 HR interview questions for a candidate with these skills: {', '.join(skills)}. Mix general behavioral questions with questions about their technical experience and growth. Return ONLY a JSON object with a 'questions' key containing a list of objects with 'q' (question text) and 'k' (list of 5 relevant keywords for scoring)."
            
            response = openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "system", "content": "You are a professional HR interviewer. Return ONLY JSON."},
                          {"role": "user", "content": prompt}],
                response_format={ "type": "json_object" }
            )
            result = json.loads(response.choices[0].message.content)
            return jsonify(result)
        except Exception as e:
            print(f"HR AI Error: {e}")
            # Fallback on error
            
    # 2. Fallback / Hardcoded Dynamic Path
    questions = random.sample(HR_DB, min(len(HR_DB), 3))
    
    # Add skill-based behavioral questions
    skill_behavioral_templates = [
        "How have you used {skill} to solve a complex problem?",
        "What do you enjoy most about working with {skill}?",
        "Tell me about a project where {skill} was a key component.",
        "How do you stay updated with the latest trends in {skill}?"
    ]
    
    relevant_skills = [s for s in skills if s.lower() in ALL_TECHNICAL_SKILLS][:2]
    for s in relevant_skills:
        q_text = random.choice(skill_behavioral_templates).format(skill=s)
        questions.append({
            "q": q_text,
            "k": [s.lower(), "experience", "project", "problem", "learn"]
        })
        
    # Final cleanup to ensure 5 questions
    if len(questions) < 5:
        remaining = 5 - len(questions)
        extra = [q for q in HR_DB if q not in questions]
        questions.extend(random.sample(extra, min(len(extra), remaining)))
        
    random.shuffle(questions)
    return jsonify({"questions": questions[:5]})

@app.route('/evaluate', methods=['POST'])
def evaluate():
    from datetime import datetime
    
    email = request.json.get("email")
    tech_data = request.json.get("tech_data", [])
    code_data = request.json.get("code_data", {}) # New: Code Score Data
    hr_data = request.json.get("hr_data", [])
    behavioral_data = request.json.get("behavioral_data", {})
    suggestions = []
    
    # 1. Tech Quiz Evaluation (MCQ-based)
    def evaluate_mcq_answers(tech_questions):
        """Evaluate MCQ answers by comparing selected vs correct indices."""
        if not tech_questions:
            return 0, []
        
        correct_count = 0
        total_questions = len(tech_questions)
        detailed_results = []
        
        for item in tech_questions:
            selected_index = item.get('selected_index', -1)
            correct_index = item.get('correct_index', -1)
            topic = item.get('topic', 'General')
            explanation = item.get('explanation', '')
            
            is_correct = (selected_index == correct_index)
            
            if is_correct:
                correct_count += 1
            else:
                # Add suggestion for incorrect answers
                if selected_index == -1:
                    suggestions.append(f"Improvement Area: **{topic}**. Suggestion: You didn't answer this question. Review the core concepts.")
                else:
                    suggestions.append(f"Improvement Area: **{topic}**. Suggestion: {explanation}")
            
            detailed_results.append({
                'topic': topic,
                'correct': is_correct,
                'explanation': explanation
            })
        
        # Calculate score out of 10
        percentage = (correct_count / total_questions) if total_questions > 0 else 0
        score = round(percentage * 10, 1)
        
        return score, detailed_results
    
    # Evaluate technical quiz
    avg_tech_quiz, tech_results = evaluate_mcq_answers(tech_data)
    
    # 2. HR Evaluation (keyword-based for open-ended questions)
    def calculate_hr_score(item):
        answer = item.get('answer', '')
        keywords = item.get('keywords', [])
        
        if not answer: 
            return 0
            
        if not keywords: 
            return 5 + (min(len(answer.split()), 5))
        
        ans_lower = answer.lower()
        matches = sum(1 for k in keywords if k.lower() in ans_lower)
        
        raw_score = (matches / len(keywords)) * 10
        if len(ans_lower.split()) < 5:
            final_score = min(raw_score, 3)
        else:
            final_score = min(10, round(raw_score + 3, 1))
            
        return final_score

    hr_scores = [calculate_hr_score(i) for i in hr_data]
    avg_hr_answers = sum(hr_scores) / len(hr_scores) if hr_scores else 0
    
    # 2. Code Evaluation
    code_score = code_data.get("score", 0)
    if code_score < 5:
        suggestions.append("Improvement Area: **Coding Skills**. Suggestion: Practice writing clean, functional code with correct syntax.")

    # 3. Behavioral Evaluation
    # Weighted combination of answer quality + visual presence - proctoring penalties
    eye_contact = behavioral_data.get('eye_contact_score', 8) # default reasonable
    expression = behavioral_data.get('expression_score', 8)
    proctoring_warnings = behavioral_data.get('proctoring_warnings', 0)
    
    # Base behavioral from HR answers + camera stats
    base_behavioral = (avg_hr_answers * 0.6) + (eye_contact * 0.2) + (expression * 0.2)
    
    # Deduct 1.5 points per warning
    behavioral_score = max(0, round(base_behavioral - (proctoring_warnings * 1.5), 2))
    
    if proctoring_warnings > 0:
        suggestions.append(f"Improvement Area: **Professionalism & Engagement**. Suggestion: You received {proctoring_warnings} proctoring warnings. Maintain consistent eye contact and stay in the camera frame to show engagement.")
    
    if eye_contact < 7:
        suggestions.append("Improvement Area: **Eye Contact**. Suggestion: Try to look at the camera more often during video interviews.")
    
    is_terminated = request.json.get("is_terminated", False)
    
    if is_terminated:
        final_score = 0.0
        status = "TERMINATED"
        avg_tech_quiz = 0.0
        code_score = 0.0
        behavioral_score = 0.0
        avg_hr_answers = 0.0
        eye_contact = 0.0
        expression = 0.0
        suggestions.append("Interview Terminated. Please follow the proctoring guidelines carefully.")
    else:
        # Final Aggregate
        # Tech Quiz: 30%
        # Code Assessment: 30%
        # HR (Answers + Behavior): 40%
        
        final_score = round(
            (avg_tech_quiz * 0.30) + 
            (code_score * 0.30) + 
            (behavioral_score * 0.40), 
        2)
        
        status = "Hired" if final_score >= 6.0 else "Needs Improvement"
    
    # Add to user history if logged in
    email = request.json.get("email")
    if email and email in USERS_DB:
        from datetime import datetime
        attempt = {
            "score": final_score,
            "status": status,
            "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "tech_avg": round(avg_tech_quiz, 2),
            "code_score": code_score,
            "behavioral": behavioral_score
        }
        USERS_DB[email]["history"].append(attempt)

    # Return Data
    return jsonify({
        "final_score": final_score,
        "status": status,
        "tech_avg": round(avg_tech_quiz, 1),
        "code_score": code_score,
        "behavioral_score": behavioral_score,
        "metrics": {
            "comm_skills": round(avg_hr_answers, 1),
            "eye_contact": eye_contact,
            "expression": expression
        },
        "suggestions": suggestions
    })


if __name__ == '__main__':
    app.run(host="127.0.0.1", port=5000, debug=True, use_reloader=True)
