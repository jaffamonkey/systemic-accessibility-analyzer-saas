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
from storage3.utils import StorageException
import logging

# Load environment variables from the .env file FIRST
load_dotenv()

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("Missing Supabase credentials in .env file!")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
logging.getLogger("httpx").setLevel(logging.WARNING)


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

        job_dir = auth_service_dir / "jobs" / job_id
        summary_path = job_dir / "full_job_summary.json"
        
        if not summary_path.exists():
            raise FileNotFoundError(f"Scanner finished, but missing summary file at {summary_path}")

        print(f"☁️ Preparing batched upload of loose files for {job_id} to Supabase Storage...")

        # Build a manifest of all files to upload with their exact cloud destinations
        upload_manifest = []

        # 1. Main summary file
        upload_manifest.append((summary_path, f"{job_id}/full_job_summary.json", "application/json"))

        # 2. Excel Workbook
        excel_path = job_dir / "analysis" / "accessibility_analysis.xlsx"
        if excel_path.exists():
            upload_manifest.append((
                excel_path, 
                f"{job_id}/accessibility_analysis.xlsx", 
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            ))

        # 3. Analysis folder (HTML dashboards, assets, etc.)
        analysis_dir = job_dir / "analysis"
        if analysis_dir.exists():
            for filepath in analysis_dir.rglob("*"):
                if filepath.is_file():
                    rel_path = filepath.relative_to(analysis_dir)
                    ct, _ = mimetypes.guess_type(filepath)
                    upload_manifest.append((filepath, f"{job_id}/{rel_path}", ct or "application/octet-stream"))

        # 4. Reports folder (Raw tool JSONs, tabbing maps, previews)
        reports_dir = job_dir / "reports"
        if reports_dir.exists():
            for filepath in reports_dir.rglob("*"):
                if filepath.is_file():
                    rel_path = filepath.relative_to(reports_dir)
                    ct, _ = mimetypes.guess_type(filepath)
                    upload_manifest.append((filepath, f"{job_id}/reports/{rel_path}", ct or "application/octet-stream"))

        # Execute batched uploads with connection pacing & retries
        chunk_size = 8  # Keep concurrent connection count low and safe
        max_retries = 3

        for i in range(0, len(upload_manifest), chunk_size):
            chunk = upload_manifest[i:i + chunk_size]
            
            for local_path, cloud_path, content_type in chunk:
                success = False
                for attempt in range(max_retries):
                    try:
                        with open(local_path, "rb") as f:
                            supabase.storage.from_("reports").upload(
                                file=f,
                                path=cloud_path,
                                file_options={
                                    "content-type": content_type,
                                    "upsert": "true",
                                    "cacheControl": "31536000"
                                }
                            )
                        success = True
                        break
                    except StorageException as e:
                        if attempt == max_retries - 1:
                            raise e
                        time.sleep(0.3 * (2 ** attempt))
                
                if not success:
                    raise RuntimeError(f"Failed to upload {local_path} after {max_retries} retries.")

            # Brief breather between chunks to let Supabase release socket connections
            time.sleep(0.15)

        print("✅ All loose files uploaded successfully!")

        # Clean up local job folder
        shutil.rmtree(job_dir, ignore_errors=True)
        
        # Read the job config to determine the job type BEFORE cleaning up the folder!
        config_data = {}
        if job_config_path.exists():
            config_data = json.loads(job_config_path.read_text(encoding="utf-8"))
        job_type = str(config_data.get("job_type") or "code").strip().lower()
        
        # Clean up local job folder now that we have the data we need
        shutil.rmtree(job_dir, ignore_errors=True)
        
        ANALYSIS_BASE_URL = "https://accessibilityreview.co.uk"
        
        if job_type == "visual":
            dashboard_url = f"{ANALYSIS_BASE_URL}/jobs/{job_id}/virtual_screenreader"
        else:
            dashboard_url = f"{ANALYSIS_BASE_URL}/jobs/{job_id}/dashboard"
            
        workbook_url = f"{ANALYSIS_BASE_URL}/jobs/{job_id}/workbook"

        has_error = (
            summary.get("auth", {}).get("status") == "error"
            or summary.get("analysis", {}).get("status") == "error"
            or any(v.get("status") == "error" for v in summary.get("tools", {}).values())
        )

        # Give the Supabase Edge CDN a moment to flush its cache and make the newly uploaded CSS/JS/JSON files publicly accessible before redirecting the user's browser
        if not has_error:
            print("⏳ Waiting 3 seconds for Supabase CDN to propagate...")
            time.sleep(3)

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