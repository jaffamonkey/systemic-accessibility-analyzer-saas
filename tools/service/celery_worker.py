import os
import json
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
def process_job_task(job_id: str, auth_service_dir: str, analysis_repo_dir: str, config_data: dict, tools: list[str]):
    """
    Celery task wrapper. We pass the raw config_data dictionary over Redis 
    so the isolated worker can build the files on its own local filesystem.
    """
    # 1. Worker creates its own local workspace
    job_dir = Path(auth_service_dir) / "jobs" / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    
    # 2. Worker writes the config file to its OWN isolated disk
    job_config_path = job_dir / "config.json"
    job_config_path.write_text(json.dumps(config_data, indent=2), encoding="utf-8")
    
    # 3. Now we can safely trigger the scanner!
    run_job_in_background(
        job_id=job_id,
        auth_service_dir=Path(auth_service_dir),
        analysis_repo_dir=Path(analysis_repo_dir),
        job_config_path=job_config_path,
        tools=tools
    )