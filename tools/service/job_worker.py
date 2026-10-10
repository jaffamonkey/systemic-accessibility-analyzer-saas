"""
Background Job Task

A wrapper function designed to be executed as an asynchronous or background 
task by the web server. It manages the database state (running, completed, failed) 
while `run_full_job` does the heavy lifting.
"""

from __future__ import annotations

import time
import shutil
import json
from datetime import datetime, UTC
from pathlib import Path
import mimetypes
from tools.service.full_job_runner import DEFAULT_TOOLS, run_full_job
from tools.service.job_db import update_job
import os
from dotenv import load_dotenv
from supabase import create_client, Client

# Load environment variables from the .env file FIRST
load_dotenv()

# Now initialize the Supabase client
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_KEY")

# Adding a quick safety check so it tells you exactly what's missing if it fails again
if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("Missing Supabase credentials in .env file!")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)


def utc_now() -> str:
    """Returns a standard ISO-8601 UTC timestamp."""
    return datetime.now(UTC).isoformat()


def run_job_in_background(
    *,
    job_id: str,
    auth_service_dir: Path,
    analysis_repo_dir: Path,
    job_config_path: Path,
    tools: list[str] | None = None,
) -> None:
    """Executes the analysis pipeline and updates the database with the outcome."""
    update_job(job_id, status="running", updated_at=utc_now())

    try:
        summary = run_full_job(
            job_id=job_id,
            job_config=job_config_path,
            auth_service_dir=auth_service_dir,
            analysis_repo_dir=analysis_repo_dir,
            tools=tools or DEFAULT_TOOLS,
            skip_analysis=False,
        )

        # 1. Define the summary_path
        summary_path = auth_service_dir / "jobs" / job_id / "full_job_summary.json"
        if not summary_path.exists():
            raise FileNotFoundError(f"Scanner finished, but missing summary file at {summary_path}")

        # ☁️ STREAMLINED SINGLE-UPLOAD LOGIC ☁️
        print(f"☁️ Bundling and uploading {job_id} to Supabase Storage...")
        
        job_dir = auth_service_dir / "jobs" / job_id
        
        # Compress the entire job output folder into a single zip archive
        archive_base = str(auth_service_dir / "jobs" / f"{job_id}_bundle")
        archive_path = shutil.make_archive(archive_base, "zip", job_dir)
        
        # Upload the single zip archive in one clean request
        with open(archive_path, "rb") as f:
            supabase.storage.from_("reports").upload(
                file=f,
                path=f"{job_id}/artifact_bundle.zip",
                file_options={
                    "content-type": "application/zip", 
                    "upsert": "true", 
                    "cacheControl": "31536000"
                }
            )
            
        # Clean up the local temporary archive file
        if os.path.exists(archive_path):
            os.remove(archive_path)

        print("✅ Upload complete!")

        # Clean up the local job folder
        shutil.rmtree(job_dir, ignore_errors=True)
        
        # Dashboard hosting URLs
        ANALYSIS_BASE_URL = "https://accessibilityreview.co.uk"
        dashboard_url = f"{ANALYSIS_BASE_URL}/jobs/{job_id}/dashboard"
        workbook_url = f"{ANALYSIS_BASE_URL}/jobs/{job_id}/workbook"

        # Determine if any stage of the pipeline failed
        has_error = (
            summary.get("auth", {}).get("status") == "error"
            or summary.get("analysis", {}).get("status") == "error"
            or any(v.get("status") == "error" for v in summary.get("tools", {}).values())
        )

        update_job(
            job_id,
            status="failed" if has_error else "completed",
            updated_at=utc_now(),
            dashboard_url=dashboard_url,
            workbook_url=workbook_url,
            summary_path=str(summary_path),
            error_message=None if not has_error else json.dumps(summary),
        )
    except Exception as exc:
        print(f"❌ PIPELINE FATAL CRASH: {repr(exc)}")
        import traceback
        traceback.print_exc()
        
        update_job(
            job_id,
            status="failed",
            updated_at=utc_now(),
            error_message=str(exc),
        )