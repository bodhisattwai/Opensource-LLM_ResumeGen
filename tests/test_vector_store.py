import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services.embedding_service import embed
from app.db.vector_store import add_job, search_jobs, delete_job, count_jobs

DUMMY_JOBS = [
    {
        "id": "job_001",
        "title": "Backend Python Engineer",
        "text": "We are looking for a Python backend engineer with FastAPI, PostgreSQL, and Docker experience. REST API design and CI/CD knowledge required.",
    },
    {
        "id": "job_002",
        "title": "Machine Learning Engineer",
        "text": "Seeking an ML engineer proficient in PyTorch, scikit-learn, and model deployment. Experience with embeddings and vector search is a plus.",
    },
    {
        "id": "job_003",
        "title": "Frontend React Developer",
        "text": "Looking for a React developer with TypeScript, CSS, and UX skills. Experience with REST APIs and agile teams preferred.",
    },
]


def seed_jobs():
    print("Seeding 3 dummy jobs...")
    for job in DUMMY_JOBS:
        embedding = embed(job["text"])
        add_job(
            job_id=job["id"],
            text=job["text"],
            embedding=embedding,
            metadata={"title": job["title"]},
        )
        print(f"  added: [{job['id']}] {job['title']}")


def test_count_after_seed():
    count = count_jobs()
    assert count >= 3, f"Expected at least 3 jobs, got {count}"
    print(f"  collection has {count} job(s)")


def test_retrieval_ml_query():
    query = "I have experience with PyTorch, model training, and deploying ML pipelines"
    hits = search_jobs(embed(query), top_k=3)

    assert len(hits) > 0, "Expected at least one result"
    top = hits[0]
    assert top["job_id"] == "job_002", (
        f"Expected ML job at rank 1, got '{top['metadata']['title']}' (score={top['score']})"
    )
    print(f"  top match: [{top['job_id']}] {top['metadata']['title']}  score={top['score']}")


def test_retrieval_backend_query():
    query = "Python developer with FastAPI, Docker, and PostgreSQL background"
    hits = search_jobs(embed(query), top_k=3)

    assert len(hits) > 0, "Expected at least one result"
    top = hits[0]
    assert top["job_id"] == "job_001", (
        f"Expected Backend job at rank 1, got '{top['metadata']['title']}' (score={top['score']})"
    )
    print(f"  top match: [{top['job_id']}] {top['metadata']['title']}  score={top['score']}")


def test_retrieval_frontend_query():
    query = "Frontend engineer skilled in React, TypeScript, and building UI components"
    hits = search_jobs(embed(query), top_k=3)

    assert len(hits) > 0, "Expected at least one result"
    top = hits[0]
    assert top["job_id"] == "job_003", (
        f"Expected Frontend job at rank 1, got '{top['metadata']['title']}' (score={top['score']})"
    )
    print(f"  top match: [{top['job_id']}] {top['metadata']['title']}  score={top['score']}")


def test_top_k_limit():
    hits = search_jobs(embed("software engineer"), top_k=2)
    assert len(hits) == 2, f"Expected 2 results, got {len(hits)}"


def test_scores_descending():
    hits = search_jobs(embed("Python backend FastAPI"), top_k=3)
    scores = [h["score"] for h in hits]
    assert scores == sorted(scores, reverse=True), f"Scores not descending: {scores}"
    print(f"  scores: {scores}")


def test_upsert_idempotent():
    before = count_jobs()
    embedding = embed(DUMMY_JOBS[0]["text"])
    add_job(DUMMY_JOBS[0]["id"], DUMMY_JOBS[0]["text"], embedding, {"title": DUMMY_JOBS[0]["title"]})
    after = count_jobs()
    assert before == after, f"Upsert should not increase count: {before} -> {after}"


TESTS = [
    test_count_after_seed,
    test_retrieval_ml_query,
    test_retrieval_backend_query,
    test_retrieval_frontend_query,
    test_top_k_limit,
    test_scores_descending,
    test_upsert_idempotent,
]

if __name__ == "__main__":
    print("Loading BGE-M3 model...\n")
    seed_jobs()
    print()

    passed = 0
    failed = 0
    for test in TESTS:
        name = test.__name__
        try:
            test()
            print(f"  PASS  {name}")
            passed += 1
        except Exception as e:
            print(f"  FAIL  {name}: {e}")
            failed += 1

    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
