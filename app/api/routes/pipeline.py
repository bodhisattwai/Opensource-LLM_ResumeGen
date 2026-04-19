from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from app.services.pipeline_service import run_pipeline, DEFAULT_SCORE_THRESHOLD
from app.api.schemas import PipelineResponse

router = APIRouter()


class PipelineRequest(BaseModel):
    resume: str = Field(..., max_length=50_000)
    top_k: int = Field(default=10, ge=1, le=50)
    score_threshold: float = Field(default=DEFAULT_SCORE_THRESHOLD, ge=0, le=100)


@router.post(
    "/run",
    response_model=PipelineResponse,
    summary="Run the full resume-to-job pipeline",
    description="Embeds the resume, retrieves the top-k matching jobs from the "
                "vector DB, scores each against the resume, optimizes the resume "
                "for every job above the score threshold, and returns ranked results.",
)
def run(payload: PipelineRequest):
    try:
        return run_pipeline(
            payload.resume,
            top_k=payload.top_k,
            score_threshold=payload.score_threshold,
        )
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))
