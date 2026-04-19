import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services.scoring_service import score_resume
from app.services.llm_service import is_ollama_running

RESUME = """
John Doe — Python Backend Engineer
5 years of experience building REST APIs with FastAPI and Django.
Proficient in PostgreSQL, Docker, and CI/CD pipelines.
Familiar with AWS and containerized deployments.
"""

JD = """
We are hiring a Backend Engineer with strong Python skills.
Requirements: FastAPI or Django, PostgreSQL, Docker, REST API design,
cloud experience (AWS/GCP), and knowledge of CI/CD workflows.
"""

if __name__ == "__main__":
    if not is_ollama_running():
        print("Ollama is not running. Start it with: ollama serve")
        sys.exit(1)

    print("Scoring resume against job description...\n")
    result = score_resume(RESUME, JD)

    print(f"Score:       {result.score}")
    print(f"Explanation:\n{result.explanation}")

    assert 0.0 <= result.score <= 100.0, "Score must be between 0 and 100"
    assert len(result.explanation) > 20, "Explanation too short"
    print("\nAll assertions passed.")
