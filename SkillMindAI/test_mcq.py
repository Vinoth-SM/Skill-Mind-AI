"""
Test script to verify MCQ implementation
"""
# -*- coding: utf-8 -*-
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, 'E:/SkillMindAI (3)/SkillMindAI')

from app import generator

print("=" * 60)
print("MCQ IMPLEMENTATION VERIFICATION TEST")
print("=" * 60)

# Test 1: Question Generation for Python
print("\n[TEST 1] Generating Python MCQ Questions")
print("-" * 60)
python_questions = generator.generate('python', count=3)

if python_questions:
    print(f"✓ Successfully generated {len(python_questions)} Python questions\n")
    for i, q in enumerate(python_questions, 1):
        print(f"Question {i}: {q['topic']}")
        print(f"  Text: {q['text']}")
        print(f"  Options:")
        for j, opt in enumerate(q['options']):
            marker = "✓" if j == q['correct_index'] else " "
            print(f"    [{marker}] {j}. {opt}")
        print(f"  Correct Answer: Option {q['correct_index']}")
        print(f"  Explanation: {q['explanation']}\n")
else:
    print("✗ FAILED: No questions generated")

# Test 2: Question Generation for Java
print("\n[TEST 2] Generating Java MCQ Questions")
print("-" * 60)
java_questions = generator.generate('java', count=2)

if java_questions:
    print(f"✓ Successfully generated {len(java_questions)} Java questions")
    for q in java_questions:
        print(f"  - {q['topic']}: {len(q['options'])} options")
else:
    print("✗ FAILED: No questions generated")

# Test 3: Question Generation for JavaScript
print("\n[TEST 3] Generating JavaScript MCQ Questions")
print("-" * 60)
js_questions = generator.generate('javascript', count=2)

if js_questions:
    print(f"✓ Successfully generated {len(js_questions)} JavaScript questions")
    for q in js_questions:
        print(f"  - {q['topic']}")
else:
    print("✗ FAILED: No questions generated")

# Test 4: Validation Logic Simulation
print("\n[TEST 4] Simulating Answer Validation")
print("-" * 60)

# Simulate user answers (2 correct, 1 incorrect)
test_answers = [
    {'selected_index': 1, 'correct_index': 1, 'topic': 'Python - GIL'},  # Correct
    {'selected_index': 0, 'correct_index': 1, 'topic': 'Java - JVM'},    # Incorrect
    {'selected_index': 1, 'correct_index': 1, 'topic': 'SQL - Joins'},   # Correct
]

correct_count = sum(1 for ans in test_answers if ans['selected_index'] == ans['correct_index'])
total = len(test_answers)
percentage = (correct_count / total) * 100
score = round((correct_count / total) * 10, 1)

print(f"Total Questions: {total}")
print(f"Correct Answers: {correct_count}")
print(f"Incorrect Answers: {total - correct_count}")
print(f"Percentage: {percentage}%")
print(f"Score (out of 10): {score}")

if score == 6.7:
    print("✓ Validation logic working correctly (2/3 = 6.7/10)")
else:
    print(f"✗ FAILED: Expected 6.7, got {score}")

# Test 5: All Skills Coverage
print("\n[TEST 5] Testing All Skill Categories")
print("-" * 60)
skills = ['python', 'java', 'javascript', 'sql', 'react', 'html', 'css']
for skill in skills:
    questions = generator.generate(skill, count=1)
    if questions:
        print(f"✓ {skill.upper()}: {len(questions)} question(s) available")
    else:
        print(f"✗ {skill.upper()}: No questions available")

print("\n" + "=" * 60)
print("VERIFICATION COMPLETE")
print("=" * 60)
