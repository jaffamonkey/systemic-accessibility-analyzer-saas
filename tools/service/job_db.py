"""
Job Database Manager (Supabase Edition)

Provides a lightweight wrapper to interact with the Supabase PostgreSQL database
to persist job configurations, track execution statuses, and store links.
"""

from __future__ import annotations
import os
from typing import Any

from dotenv import load_dotenv
from supabase import create_client, Client
import time
from postgrest.exceptions import APIError

# Load environment variables
load_dotenv()

# Initialize Supabase client using the Service Role key
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("Missing Supabase credentials in .env file!")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)


def init_db() -> None:
    """
    Table creation is now handled natively in the Supabase SQL Editor.
    This function is kept as a no-op to prevent breaking existing imports.
    """
    pass


def create_job(record: dict[str, Any]) -> None:
    """Inserts a new job record into the database."""
    data = {
        "id": record["id"],
        "user_id": record.get("user_id"),
        "public_slug": record["public_slug"],
        "created_at": record["created_at"],
        "updated_at": record["updated_at"],
        "status": record["status"],
        "job_config_path": record.get("job_config_path"),
        "login_url": record.get("login_url"),
        "urls_json": record.get("urls", []),
        "tools_json": record.get("tools", []),
        "dashboard_url": record.get("dashboard_url"),
        "workbook_url": record.get("workbook_url"),
        "summary_path": record.get("summary_path"),
        "error_message": record.get("error_message"),
        "job_type": record.get("job_type"),
        "device_type": record.get("device_type"),
        "job_name": record.get("job_name")
    }
    
    # Filter out None values to prevent database schema errors if columns don't exist yet
    data = {k: v for k, v in data.items() if v is not None}
    
    supabase.table("jobs").insert(data).execute()

def update_job(job_id: str, **fields: Any) -> None:
    """Dynamically updates specific fields for an existing job with retry protection against 504 timeouts."""
    if not fields:
        return
    
    retries = 3
    delay = 1.5
    for attempt in range(retries):
        try:
            supabase.table("jobs").update(fields).eq("id", job_id).execute()
            return
        except (APIError, Exception) as e:
            if attempt == retries - 1:
                raise
            print(f"⚠️ Supabase update timeout/error for job {job_id} (attempt {attempt + 1}/{retries}), retrying...: {e}")
            time.sleep(delay)
            delay *= 2  # Exponential backoff


def list_jobs(limit: int = 100) -> list[dict]:
    """Retrieves the most recent jobs, ordered by creation date."""
    response = supabase.table("jobs").select("*").order("created_at", desc=True).limit(limit).execute()
    return response.data


def get_job(job_id: str) -> dict[str, Any] | None:
    """Retrieves a specific job by its internal ID."""
    response = supabase.table("jobs").select("*").eq("id", job_id).execute()
    return response.data[0] if response.data else None


def get_job_by_slug(slug: str) -> dict[str, Any] | None:
    """Retrieves a specific job by its public-facing slug."""
    response = supabase.table("jobs").select("*").eq("public_slug", slug).execute()
    return response.data[0] if response.data else None

def get_existing_user_job(user_id: str) -> dict[str, Any] | None:
    """Checks if the user already has a job in the system."""
    response = supabase.table("jobs").select("*").eq("user_id", user_id).execute()
    return response.data[0] if response.data else None

def purge_job_storage(bucket_name: str, folder_path: str) -> None:
    """Lists and deletes all files within a job's storage folder."""
    try:
        # 1. Ask Supabase for a list of all files inside this job's folder
        files = supabase.storage.from_(bucket_name).list(folder_path)
        
        if not files:
            return

        # 2. Extract the file names and build their exact deletion paths
        paths_to_delete = [f"{folder_path}/{file['name']}" for file in files]
        
        # 3. Nuke them all in one API call
        if paths_to_delete:
            supabase.storage.from_(bucket_name).remove(paths_to_delete)
            
    except Exception as e:
        print(f"Failed to purge storage for {folder_path}: {e}")

def delete_job_record(job_id: str) -> None:
    """Removes the orphaned job row from PostgreSQL."""
    supabase.table("jobs").delete().eq("id", job_id).execute()