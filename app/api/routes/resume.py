from fastapi import APIRouter, HTTPException
from app.api.schemas import ResumeInput, ScoreResult, OptimizeResponse
from app.services.scoring_service import score_resume
from app.services.resume_service import optimize_resume

router = APIRouter()


@router.post(
    "/score",
    response_model=ScoreResult,
    summary="Score a resume against a job description",
    description="Embeds both texts, computes cosine similarity as a 0–100 score, "
                "and returns an LLM-generated explanation of the match quality.",
)
def score(payload: ResumeInput):
    try:
        return score_resume(payload.resume, payload.jd)
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.post(
    "/optimize",
    response_model=OptimizeResponse,
    summary="Optimize a resume for a specific job description",
    description="Rewrites the resume to better target the given JD, with "
                "anti-hallucination guards that flag missing skills.",
)
def optimize(payload: ResumeInput):
    try:
        result = optimize_resume(payload.resume, payload.jd)
        return OptimizeResponse(optimized_resume=result)
    except (RuntimeError, ValueError) as e:
        raise HTTPException(status_code=502, detail=str(e))
