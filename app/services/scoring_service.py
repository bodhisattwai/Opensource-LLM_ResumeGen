import json
import re
from functools import lru_cache

import numpy as np

from app.services.embedding_service import embed
from app.services.llm_service import call_llm
from app.utils.prompt_loader import load_prompt
from app.db.vector_store import search_jobs
from app.api.schemas import ScoreResult, JobRequest, JobMatchResponse, JobMatch


@lru_cache(maxsize=1)
def _get_prompt_template() -> str:
    return load_prompt("scoring_prompt")


def _cosine_to_percent(vec_a: list[float], vec_b: list[float]) -> float:
    raw = float(np.dot(np.array(vec_a), np.array(vec_b)))
    # cosine similarity is [-1, 1]; clamp to [0, 1] then scale to percentage
    return round(max(0.0, min(1.0, raw)) * 100, 1)


def _extract_json(text: str) -> dict:
    # strip markdown code fences if present
    text = re.sub(r"```(?:json)?|```", "", text).strip()
    # find the first {...} block in case the model adds extra commentary
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError(f"No JSON object found in LLM output: {text!r}")
    return json.loads(match.group())


def _call_llm_with_retry(prompt: str, max_attempts: int = 2) -> dict:
    last_raw = ""
    for attempt in range(1, max_attempts + 1):
        last_raw = call_llm(prompt)
        try:
            data = _extract_json(last_raw)
            if "explanation" not in data or not isinstance(data["explanation"], str):
                raise ValueError(f"Missing or invalid 'explanation' key: {data}")
            return data
        except (json.JSONDecodeError, ValueError) as exc:
            if attempt == max_attempts:
                raise RuntimeError(
                    f"LLM returned invalid JSON after {max_attempts} attempts. Last error: {exc}\n"
                    f"Last response: {last_raw!r}"
                ) from exc
    # Unreachable — the final attempt always raises on failure
    raise RuntimeError("LLM retry loop exited unexpectedly.")


def score_resume(
    resume_text: str,
    job_description: str,
    resume_embedding: list[float] | None = None,
) -> ScoreResult:
    # Step 1 & 2: embed resume and JD (skip resume if pre-computed)
    if resume_embedding is None:
        resume_embedding = embed(resume_text)
    jd_embedding = embed(job_description)

    # Step 3: cosine similarity → percentage
    score = _cosine_to_percent(resume_embedding, jd_embedding)

    # Step 4: LLM reasoning with JSON validation + one retry
    prompt = _get_prompt_template().format(
        score=score,
        resume=resume_text,
        job_description=job_description,
    )
    data = _call_llm_with_retry(prompt)

    return ScoreResult(score=score, explanation=data["explanation"].strip())


def match_jobs(payload: JobRequest) -> JobMatchResponse:
    query_embedding = embed(payload.resume_text)
    hits = search_jobs(query_embedding, top_k=payload.top_k)

    matches = [
        JobMatch(
            job_id=hit["job_id"],
            title=hit["metadata"].get("title", "Unknown"),
            similarity=hit["score"],
        )
        for hit in hits
    ]
    return JobMatchResponse(matches=matches)
