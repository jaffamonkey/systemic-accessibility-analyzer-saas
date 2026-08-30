import os
from celery import Celery
from pathlib import Path
from tools.service.job_worker import run_job_in_background

# Configure Redis as both the message broker and the result backend
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "accessibility_tasks",
    broker=REDIS_URL,
    backend=REDIS_URL
)

@celery_app.task(name="run_accessibility_scan")
def process_job_task(job_id: str, auth_service_dir: str, analysis_repo_dir: str, job_config_path: str, tools: list[str]):
    """
    Celery task wrapper. We pass strings instead of Path objects 
    because Celery must serialize arguments to JSON for Redis.
    """
    # Convert strings back to Path objects for your existing function
    run_job_in_background(
        job_id=job_id,
        auth_service_dir=Path(auth_service_dir),
        analysis_repo_dir=Path(analysis_repo_dir),
        job_config_path=Path(job_config_path),
        tools=tools
    )