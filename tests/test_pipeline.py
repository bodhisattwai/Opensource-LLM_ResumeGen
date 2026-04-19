import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services.pipeline_service import run_pipeline, DEFAULT_SCORE_THRESHOLD

SCORE_THRESHOLD = DEFAULT_SCORE_THRESHOLD  # 65.0
from app.services.embedding_service import embed
from app.db.vector_store import add_job
from app.services.llm_service import is_ollama_running

RESUME = """
Alex Johnson
alex@email.com | github.com/alexj

Experience
----------
Backend Engineer — TechCorp (2020–Present)
- Built REST APIs with FastAPI and Python serving 1M+ requests/day
- Managed PostgreSQL databases and wrote optimised queries
- Deployed services on AWS EC2 and S3 with Docker containers
- Set up GitHub Actions CI/CD pipelines
- Wrote unit and integration tests with pytest

Junior Developer — DevStart (2018–2020)
- Developed Python scripts for data automation
- Worked with Git and contributed to code reviews

Education
---------
B.Sc. Software Engineering — Tech University, 2018

Skills
------
Python, FastAPI, PostgreSQL, Docker, AWS, Git, pytest, SQL
"""

SEED_JOBS = [
    {
        "id": "pipe_job_001",
        "title": "Senior Python Backend Engineer",
        "text": (
            "We are looking for a Senior Python Backend Engineer to build and scale our API platform. "
            "Requirements: 4+ years of Python, FastAPI or Django, PostgreSQL with query optimization, "
            "Docker and containerized deployments, AWS (EC2, S3, Lambda), CI/CD with GitHub Actions, "
            "pytest for unit and integration testing, strong Git workflow. "
            "You will own the design of REST APIs, write OpenAPI docs, and mentor junior engineers."
        ),
    },
    {
        "id": "pipe_job_002",
        "title": "Machine Learning Engineer",
        "text": (
            "Seeking a Machine Learning Engineer to develop and deploy production ML models. "
            "Requirements: PyTorch or TensorFlow, MLflow experiment tracking, model serving with "
            "TorchServe or FastAPI, feature engineering with pandas and numpy, GPU cluster experience, "
            "Kubernetes for model deployment, strong Python and SQL skills. "
            "You will train large-scale models, build ML pipelines, and collaborate with data scientists."
        ),
    },
    {
        "id": "pipe_job_003",
        "title": "DevOps Engineer",
        "text": (
            "We need a DevOps Engineer to own our cloud infrastructure and delivery pipelines. "
            "Requirements: Kubernetes and Helm, Terraform for IaC, AWS (EKS, RDS, CloudWatch), "
            "Docker, GitHub Actions and Jenkins CI/CD, Prometheus and Grafana monitoring, "
            "strong scripting skills in Python or Bash. "
            "You will manage multi-environment deployments, improve observability, and reduce MTTR."
        ),
    },
]


def seed():
    for job in SEED_JOBS:
        add_job(job["id"], job["text"], embed(job["text"]), {"title": job["title"]})
    print(f"  Seeded {len(SEED_JOBS)} jobs.")


def test_returns_pipeline_response(response):
    assert hasattr(response, "results")
    assert hasattr(response, "total_retrieved")
    assert hasattr(response, "total_above_threshold")

def test_retrieved_count(response):
    assert response.total_retrieved > 0, "Expected at least one job retrieved"
    print(f"  retrieved={response.total_retrieved}, above_threshold={response.total_above_threshold}")

def test_all_scores_above_threshold(response):
    for r in response.results:
        assert r.score >= SCORE_THRESHOLD, (
            f"Job '{r.title}' scored {r.score} — below threshold {SCORE_THRESHOLD}"
        )

def test_ranked_descending(response):
    scores = [r.score for r in response.results]
    assert scores == sorted(scores, reverse=True), f"Results not ranked: {scores}"

def test_each_result_has_optimized_resume(response):
    for r in response.results:
        assert r.optimized_resume.strip(), f"Empty optimized_resume for job '{r.title}'"

def test_each_result_has_explanation(response):
    for r in response.results:
        assert len(r.explanation) > 20, f"Explanation too short for job '{r.title}'"

def test_backend_job_in_results(response):
    ids = [r.job_id for r in response.results]
    assert "pipe_job_001" in ids, (
        f"Expected Backend Engineer job in results — resume is a strong match. Got: {ids}"
    )


TESTS = [
    test_returns_pipeline_response,
    test_retrieved_count,
    test_all_scores_above_threshold,
    test_ranked_descending,
    test_each_result_has_optimized_resume,
    test_each_result_has_explanation,
    test_backend_job_in_results,
]


if __name__ == "__main__":
    if not is_ollama_running():
        print("Ollama is not running. Start it with: ollama serve")
        sys.exit(1)

    print("Seeding jobs...")
    seed()

    print("\nRunning end-to-end pipeline...\n")
    response = run_pipeline(RESUME, top_k=10, score_threshold=SCORE_THRESHOLD)

    print(f"Retrieved : {response.total_retrieved}")
    print(f"Above {SCORE_THRESHOLD}% : {response.total_above_threshold}")
    print()
    for r in response.results:
        print(f"  [{r.score:5.1f}%] {r.title} ({r.job_id})")
        print(f"           {r.explanation[:120]}...")
        print()

    passed = failed = 0
    for test in TESTS:
        try:
            test(response)
            print(f"  PASS  {test.__name__}")
            passed += 1
        except Exception as e:
            print(f"  FAIL  {test.__name__}: {e}")
            failed += 1

    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
