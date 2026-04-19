import sys
import os
import re
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services.resume_service import optimize_resume
from app.services.llm_service import is_ollama_running

RESUME = """
Jane Smith
jane@email.com | github.com/janesmith

Experience
----------
Backend Developer — Acme Corp (2021–Present)
- Wrote Python scripts for data processing
- Worked on APIs using Flask
- Used Git for version control
- Helped with deployments on AWS

Junior Developer — StartupXYZ (2019–2021)
- Built small web features using Python and JavaScript
- Fixed bugs and wrote unit tests

Education
---------
B.Sc. Computer Science — State University, 2019

Skills
------
Python, Flask, Git, AWS, JavaScript, SQL
"""

JD = """
We are hiring a Senior Backend Engineer to join our platform team.

Requirements:
- 4+ years of Python backend development
- FastAPI or Django (Flask acceptable)
- RESTful API design and documentation (OpenAPI/Swagger)
- PostgreSQL and query optimization
- Docker and containerized deployments
- AWS (EC2, S3, Lambda)
- CI/CD pipelines (GitHub Actions or similar)
- Unit and integration testing (pytest)
- Strong Git workflow (branching, PRs, code review)
"""

# Skills in the JD that are completely absent from the original resume
ABSENT_SKILLS = ["PostgreSQL", "Docker", "pytest", "FastAPI", "Django"]

# Skills that ARE in the original resume and must survive
PRESENT_SKILLS = ["Python", "Flask", "AWS", "Git", "SQL"]


def test_returns_non_empty_string(result: str):
    assert isinstance(result, str) and len(result.strip()) > 0

def test_not_shorter_than_threshold(result: str):
    assert len(result) >= len(RESUME) * 0.4, "Output too short — possible truncation"

def test_present_keywords_retained(result: str):
    missing = [kw for kw in PRESENT_SKILLS if kw.lower() not in result.lower()]
    assert not missing, f"Original skills dropped from output: {missing}"

def test_no_hallucinated_skills(result: str):
    # Extract only the Skills section — that's what ATS scanners weight most
    # and what _scrub_hallucinations is responsible for.
    skills_match = re.search(
        r"Skills\s*\n[-=]*\s*\n?(.*?)(\n[A-Z]|\Z)", result, re.IGNORECASE | re.DOTALL
    )
    skills_text = skills_match.group(1) if skills_match else result

    hallucinated = [
        skill for skill in ABSENT_SKILLS
        if skill.lower() in skills_text.lower()
        and f"[MISSING: {skill}" not in result
        and f"[MISSING:{skill}" not in result
    ]
    assert not hallucinated, (
        f"Absent skills present in Skills section without [MISSING:] flag: {hallucinated}"
    )

def test_gaps_section_present(result: str):
    assert "[MISSING" in result, (
        "Expected [MISSING: ...] placeholders for required skills absent from the original resume"
    )

def test_standard_sections_present(result: str):
    for section in ("Experience", "Skills", "Education"):
        assert section.lower() in result.lower(), f"Standard section missing: '{section}'"


TESTS = [
    test_returns_non_empty_string,
    test_not_shorter_than_threshold,
    test_present_keywords_retained,
    test_no_hallucinated_skills,
    test_gaps_section_present,
    test_standard_sections_present,
]

if __name__ == "__main__":
    if not is_ollama_running():
        print("Ollama is not running. Start it with: ollama serve")
        sys.exit(1)

    print("Optimizing resume (single LLM call)...\n")
    result = optimize_resume(RESUME, JD)

    print("=" * 60)
    print(result)
    print("=" * 60 + "\n")

    passed = failed = 0
    for test in TESTS:
        try:
            test(result)
            print(f"  PASS  {test.__name__}")
            passed += 1
        except Exception as e:
            print(f"  FAIL  {test.__name__}: {e}")
            failed += 1

    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
