import logging
from concurrent.futures import ThreadPoolExecutor, as_completed

from app.services.embedding_service import embed
from app.services.scoring_service import score_resume
from app.services.resume_service import optimize_resume
from app.db.vector_store import search_jobs
from app.api.schemas import JobResult, PipelineResponse

logger = logging.getLogger(__name__)

DEFAULT_SCORE_THRESHOLD = 65.0
DEFAULT_RETRIEVE = 10


def _process_job(
    resume: str,
    job: dict,
    score_threshold: float,
    resume_embedding: tuple[float, ...],
) -> JobResult | None:
    """Score one job and, if it passes the threshold, optimize the resume for it."""
    jd = job["text"]
    meta = job["metadata"]

    score_result = score_resume(resume, jd, resume_embedding=list(resume_embedding))
    if score_result.score < score_threshold:
        logger.debug("Job %s scored %.1f — below threshold, skipping.", job["job_id"], score_result.score)
        return None

    optimized = optimize_resume(resume, jd)

    return JobResult(
        job_id=job["job_id"],
        title=meta.get("title", "Unknown"),
        score=score_result.score,
        explanation=score_result.explanation,
        optimized_resume=optimized,
    )


def run_pipeline(
    resume: str,
    top_k: int = DEFAULT_RETRIEVE,
    score_threshold: float = DEFAULT_SCORE_THRESHOLD,
) -> PipelineResponse:
    # Step 1: embed resume
    resume_embedding = embed(resume)

    # Step 2: retrieve top_k candidate jobs from vector DB
    candidates = search_jobs(list(resume_embedding), top_k=top_k)
    logger.info("Retrieved %d candidate jobs.", len(candidates))

    if not candidates:
        return PipelineResponse(total_retrieved=0, total_above_threshold=0, results=[])

    # Steps 3–5: score each job, filter by threshold, and optimize — in parallel.
    # Each job runs in its own thread since score_resume and optimize_resume
    # are both blocking I/O (Ollama HTTP calls).
    results: list[JobResult] = []
    with ThreadPoolExecutor(max_workers=min(len(candidates), 4)) as pool:
        futures = {
            pool.submit(_process_job, resume, job, score_threshold, resume_embedding): job
            for job in candidates
        }
        for future in as_completed(futures):
            job = futures[future]
            try:
                result = future.result()
                if result is not None:
                    results.append(result)
            except Exception as exc:
                logger.warning("Failed to process job %s: %s", job["job_id"], exc)

    # Step 6: rank by score descending
    results.sort(key=lambda r: r.score, reverse=True)

    return PipelineResponse(
        total_retrieved=len(candidates),
        total_above_threshold=len(results),
        results=results,
    )
