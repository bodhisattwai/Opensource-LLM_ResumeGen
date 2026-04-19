from pydantic import BaseModel, Field
from typing import Optional

MAX_TEXT_LENGTH = 50_000  # ~12k words — generous but bounded


class ResumeRequest(BaseModel):
    resume_text: str = Field(..., max_length=MAX_TEXT_LENGTH)
    job_description: str = Field(..., max_length=MAX_TEXT_LENGTH)


class ResumeScoreResponse(BaseModel):
    score: float
    feedback: str
    skills_matched: list[str]
    skills_missing: list[str]


class ScoreResult(BaseModel):
    score: float          # 0–100 percentage
    explanation: str


class ResumeInput(BaseModel):
    resume: str = Field(..., max_length=MAX_TEXT_LENGTH)
    jd: str = Field(..., max_length=MAX_TEXT_LENGTH)


class OptimizeResponse(BaseModel):
    optimized_resume: str


class JobResult(BaseModel):
    job_id: str
    title: str
    score: float
    explanation: str
    optimized_resume: str


class PipelineResponse(BaseModel):
    total_retrieved: int
    total_above_threshold: int
    results: list[JobResult]


class JobRequest(BaseModel):
    resume_text: str = Field(..., max_length=MAX_TEXT_LENGTH)
    top_k: Optional[int] = Field(default=5, ge=1, le=50)


class JobMatch(BaseModel):
    job_id: str
    title: str
    similarity: float


class JobMatchResponse(BaseModel):
    matches: list[JobMatch]


class JobIngestRequest(BaseModel):
    job_id: str = Field(..., max_length=200)
    title: str = Field(..., max_length=500)
    description: str = Field(..., max_length=MAX_TEXT_LENGTH)
