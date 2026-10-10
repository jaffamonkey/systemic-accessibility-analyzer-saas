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

        # 1. Define the summary_path (this got accidentally deleted!)
        summary_path = auth_service_dir / "jobs" / job_id / "full_job_summary.json"

       # ☁️ SUPABASE UPLOAD LOGIC ☁️
        print(f"☁️ Uploading {job_id} to Supabase Storage...")
        
        # 1. Upload the main summary file
        if not summary_path.exists():
            raise FileNotFoundError(f"Scanner finished, but missing summary file at {summary_path}")
            
        with open(summary_path, "rb") as f:
            supabase.storage.from_("reports").upload(
                file=f,
                path=f"{job_id}/full_job_summary.json",
                file_options={"content-type": "application/json", "upsert": "true", "cacheControl": "31536000"}
            )

        # 1.5 Upload the Excel workbook
        excel_path = auth_service_dir / "jobs" / job_id / "analysis" / "accessibility_analysis.xlsx"
        if excel_path.exists():
            print(f"☁️ Uploading {job_id} Excel Workbook to Supabase...")
            with open(excel_path, "rb") as f:
                supabase.storage.from_("reports").upload(
                    file=f,
                    path=f"{job_id}/accessibility_analysis.xlsx",
                    file_options={
                        # Explicitly set the Excel MIME type so browsers download it correctly
                        "content-type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", 
                        "upsert": "true",
                        "cacheControl": "31536000"
                    }
                )

        # 2. Loop through and upload the analysis folder with a tiny pacing delay
        analysis_dir = auth_service_dir / "jobs" / job_id / "analysis"
        if analysis_dir.exists():
            for filepath in analysis_dir.rglob("*"):
                if filepath.is_file():
                    relative_path = filepath.relative_to(analysis_dir)
                    cloud_path = f"{job_id}/{relative_path}"
                    
                    content_type, _ = mimetypes.guess_type(filepath)
                    if not content_type:
                        content_type = "application/octet-stream"
                    
                    with open(filepath, "rb") as f:
                        supabase.storage.from_("reports").upload(
                            file=f,
                            path=cloud_path,
                            file_options={"content-type": content_type, "upsert": "true", "cacheControl": "31536000"}
                        )
                    time.sleep(0.02) 

        # 3. Loop through and upload the entire 'reports' folder (Raw JSON Tool Data)
        reports_dir = auth_service_dir / "jobs" / job_id / "reports"
        if reports_dir.exists():
            for filepath in reports_dir.rglob("*"):
                if filepath.is_file():
                    relative_path = filepath.relative_to(reports_dir)
                    # Notice we add /reports/ into the cloud_path here!
                    cloud_path = f"{job_id}/reports/{relative_path}"
                    
                    content_type, _ = mimetypes.guess_type(filepath)
                    if not content_type:
                        content_type = "application/octet-stream"
                    
                    with open(filepath, "rb") as f:
                        supabase.storage.from_("reports").upload(
                            file=f,
                            path=cloud_path,
                            file_options={"content-type": content_type, "upsert": "true", "cacheControl": "31536000"}
                        )

        print("✅ Upload complete!")

        # Define job_dir explicitly if it wasn't declared earlier in the function
        job_dir = auth_service_dir / "jobs" / job_id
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
        print(f"❌ PIPELINE FATAL CRASH: {repr(exc)}") # <--- ADD THIS
        import traceback
        traceback.print_exc() # <--- ADD THIS TO SEE THE FULL TRACE
        
        update_job(
            job_id,
            status="failed",
            updated_at=utc_now(),
            error_message=str(exc),
        )