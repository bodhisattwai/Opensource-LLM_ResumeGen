from fastapi import APIRouter
from app.services.llm_service import is_ollama_running
from app.db.vector_store import count_jobs

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check():
    ollama_ok = is_ollama_running()
    try:
        job_count = count_jobs()
        chroma_ok = True
    except Exception:
        job_count = -1
        chroma_ok = False

    status = "ok" if (ollama_ok and chroma_ok) else "degraded"
    return {
        "status": status,
        "ollama": ollama_ok,
        "chroma": chroma_ok,
        "chroma_job_count": job_count,
    }
