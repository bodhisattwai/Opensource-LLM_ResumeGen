from fastapi import APIRouter, HTTPException
from app.api.schemas import JobRequest, JobMatchResponse, JobIngestRequest
from app.services.scoring_service import match_jobs
from app.services.embedding_service import embed
from app.db.vector_store import add_job

router = APIRouter()


@router.post(
    "/match",
    response_model=JobMatchResponse,
    summary="Find jobs matching a resume",
    description="Embeds the resume and returns the top-k most similar jobs "
                "from the vector database, ranked by cosine similarity.",
)
def match_resume_to_jobs(payload: JobRequest):
    try:
        return match_jobs(payload)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/ingest",
    summary="Add a job to the vector database",
    description="Embeds the job description and upserts it into ChromaDB. "
                "Idempotent — re-posting the same job_id updates the existing record.",
)
def ingest_job(payload: JobIngestRequest):
    try:
        embedding = embed(payload.description)
        add_job(
            job_id=payload.job_id,
            text=payload.description,
            embedding=embedding,
            metadata={"title": payload.title},
        )
        return {"status": "indexed", "job_id": payload.job_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
