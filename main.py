from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import health, resume, jobs, pipeline
from app.core.logging_config import setup_logging

setup_logging()

app = FastAPI(
    title="AI Resume Backend",
    version="1.0.0",
    description="AI-powered resume scoring, optimization, and job matching API.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(resume.router, prefix="/api/v1/resume", tags=["Resume"])
app.include_router(jobs.router, prefix="/api/v1/jobs", tags=["Jobs"])
app.include_router(pipeline.router, prefix="/api/v1/pipeline", tags=["Pipeline"])
