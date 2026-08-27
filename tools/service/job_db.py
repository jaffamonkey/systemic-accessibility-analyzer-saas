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
        "user_id": record.get("user_id"), # 👈 Add this new line!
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
    }
    supabase.table("jobs").insert(data).execute()


def update_job(job_id: str, **fields: Any) -> None:
    """Dynamically updates specific fields for an existing job."""
    if not fields:
        return
    supabase.table("jobs").update(fields).eq("id", job_id).execute()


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