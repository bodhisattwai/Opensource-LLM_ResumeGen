from app.db.chroma_client import get_collection

JOBS_COLLECTION = "jobs"


def _jobs():
    return get_collection(JOBS_COLLECTION)


def add_job(job_id: str, text: str, embedding: list[float], metadata: dict | None = None) -> None:
    _jobs().upsert(
        ids=[job_id],
        documents=[text],
        embeddings=[embedding],
        metadatas=[{"source": "job", **(metadata or {})}]
    )


def search_jobs(query_embedding: list[float], top_k: int = 5) -> list[dict]:
    results = _jobs().query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        include=["documents", "metadatas", "distances"],
    )

    hits = []
    for i, job_id in enumerate(results["ids"][0]):
        hits.append({
            "job_id": job_id,
            "text": results["documents"][0][i],
            "metadata": results["metadatas"][0][i],
            "score": round(1 - results["distances"][0][i], 4),
        })
    return hits


def delete_job(job_id: str) -> None:
    _jobs().delete(ids=[job_id])


def count_jobs() -> int:
    return _jobs().count()
