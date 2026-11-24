"""
Analyzer API & Web Server

This is the primary FastAPI application that powers the Systemic Accessibility Analyzer.
It serves a dual purpose:
1. An API for kicking off analysis jobs and extracting BI metrics.
2. A web server for hosting the interactive HTML dashboard and its static assets.
"""

from __future__ import annotations

import json
import os
import sys
import secrets
import mimetypes
import io
import zipfile
import math
import hashlib
import ipaddress
import posixpath
import re
import socket
import tempfile
import threading
import time

from urllib.parse import urlparse
from io import BytesIO
from pathlib import Path
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException, Request, Depends, Query, Form, Response
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from dotenv import load_dotenv
from supabase import create_client, Client

# 1. A bulletproof way to get the absolute path to the project root
project_root = str(Path(__file__).resolve().parent.parent.parent)

# 2. Force Python to check the root directory first
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# 3. The fully corrected import
from tools.service.job_db import get_existing_user_job, purge_job_storage, delete_job_record, create_job
from analyzer.adapters import load_adapters
from analyzer.adapters.registry import ADAPTERS
from analyzer.analyzer.component_detector import get_emerging_patterns
from analyzer.exports.xlsx_exporter import export_xlsx
from analyzer.services.analysis_runner import build_analysis_outputs
from analyzer.services.bi_fields import humanize_page_key
from analyzer.services.cluster_engine import build_clusters
from analyzer.services.metrics_engine import calculate_metrics, get_suggested_components
from analyzer.services.processing_engine import process_rows
from analyzer.services.report_loader import load_reports, inspect_report_inventory
from analyzer.analyzer.component_learning import load_learning
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from analyzer.services.ai_agent_service import get_ai_code_fix

security = HTTPBearer(auto_error=False)

import re
import posixpath
from urllib.parse import urlparse

# Load environment variables BEFORE auth helpers & client init
load_dotenv()

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_KEY")
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# Comma-separated list in Railway env, e.g. "you@example.com,co-admin@example.com"
ADMIN_EMAILS = {
    email.strip().lower()
    for email in os.environ.get("ADMIN_EMAILS", "").split(",")
    if email.strip()
}
INTERNAL_API_KEY = os.environ.get("INTERNAL_API_KEY", "").strip()

_CACHE_MISSING = object()

class _TTLCache:
    """Bounded, thread-safe in-memory TTL cache for auth and job ownership lookups."""

    def __init__(self, ttl_seconds: int = 60, max_size: int = 1024):
        self._ttl = ttl_seconds
        self._max_size = max_size
        self._store: dict[str, tuple[float, object]] = {}
        self._lock = threading.Lock()

    def get(self, key: str):
        now = time.monotonic()
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return _CACHE_MISSING
            expires_at, value = entry
            if now >= expires_at:
                self._store.pop(key, None)
                return _CACHE_MISSING
            return value

    def set(self, key: str, value: object) -> None:
        now = time.monotonic()
        with self._lock:
            if len(self._store) >= self._max_size:
                expired = [k for k, (exp, _) in self._store.items() if now >= exp]
                for k in expired:
                    self._store.pop(k, None)
                if len(self._store) >= self._max_size:
                    self._store.pop(next(iter(self._store)), None)
            self._store[key] = (now + self._ttl, value)

    def invalidate(self, key: str) -> None:
        with self._lock:
            self._store.pop(key, None)


_AUTH_USER_CACHE = _TTLCache(ttl_seconds=45, max_size=512)
_JOB_OWNER_CACHE = _TTLCache(ttl_seconds=60, max_size=2048)


def _extract_token(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = None,
) -> str | None:
    """Extracts a Supabase JWT from either the Authorization header or the session cookie."""
    if credentials and credentials.credentials:
        return credentials.credentials
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header.split(" ", 1)[1].strip()
    return request.cookies.get("sb-access-token")


def _get_user_from_token(token: str | None):
    if not token:
        raise HTTPException(status_code=401, detail="Authentication required.")

    # Never store raw JWTs as dict keys in memory
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    cached_user = _AUTH_USER_CACHE.get(token_hash)
    if cached_user is not _CACHE_MISSING:
        return cached_user

    try:
        user_response = supabase.auth.get_user(token)
        user = user_response.user
        if not user:
            raise HTTPException(status_code=401, detail="Invalid session token.")
        _AUTH_USER_CACHE.set(token_hash, user)
        return user
    except HTTPException:
        raise
    except Exception as e:
        print(f"Auth verification failed: {e}")
        raise HTTPException(status_code=401, detail="Authentication failed.")


def verify_authenticated_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
):
    """Validates the Supabase JWT token (Bearer header or cookie)."""
    return _get_user_from_token(_extract_token(request, credentials))


def verify_lifetime_subscriber(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
):
    """Validates JWT and enforces lifetime tier."""
    user = _get_user_from_token(_extract_token(request, credentials))
    try:
        profile = (
            supabase.table("profiles")
            .select("subscription_tier")
            .eq("id", user.id)
            .execute()
        )
        tier = (
            profile.data[0].get("subscription_tier", "free")
            if profile.data
            else "free"
        ).strip().lower()
    except Exception as e:
        print(f"Tier lookup failed for {user.id}: {e}")
        raise HTTPException(status_code=500, detail="Could not verify subscription tier.")

    if tier not in ("lifetime", "founder", "pro", "enterprise"):
        raise HTTPException(
            status_code=403,
            detail="Access denied. This feature requires a lifetime subscription.",
        )
    return user


def verify_admin_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
):
    """Restricts admin pages and internal lists to emails listed in ADMIN_EMAILS."""
    user = _get_user_from_token(_extract_token(request, credentials))
    user_email = (getattr(user, "email", None) or "").strip().lower()
    if not ADMIN_EMAILS or user_email not in ADMIN_EMAILS:
        raise HTTPException(status_code=403, detail="Admin access required.")
    return user


def verify_internal_or_admin(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
):
    """Allows either a valid X-Internal-API-Key header or an authenticated admin user."""
    provided_key = request.headers.get("X-Internal-API-Key", "").strip()
    if INTERNAL_API_KEY and provided_key and secrets.compare_digest(provided_key, INTERNAL_API_KEY):
        return {"internal": True}
    return verify_admin_user(request, credentials)


def _validate_job_id(job_id: str) -> str:
    """Rejects path traversal or illegal characters in job_id."""
    if not job_id or not re.fullmatch(r"[A-Za-z0-9._-]+", job_id) or ".." in job_id:
        raise HTTPException(status_code=400, detail="Invalid job ID.")
    return job_id


def verify_job_ownership(job_id: str, request: Request):
    """Verifies job ownership (with short TTL cache) and fails CLOSED on orphaned jobs."""
    _validate_job_id(job_id)
    user = _get_user_from_token(_extract_token(request))

    job_user_id = _JOB_OWNER_CACHE.get(job_id)
    if job_user_id is _CACHE_MISSING:
        try:
            job_record = supabase.table("jobs").select("user_id").eq("id", job_id).execute()
        except Exception as e:
            print(f"Job ownership lookup failed for {job_id}: {e}")
            raise HTTPException(status_code=500, detail="Could not verify job ownership.")

        if not job_record.data:
            raise HTTPException(status_code=404, detail="Job not found.")

        job_user_id = job_record.data[0].get("user_id")
        _JOB_OWNER_CACHE.set(job_id, job_user_id)

    user_email = (getattr(user, "email", None) or "").strip().lower()
    is_admin = bool(ADMIN_EMAILS and user_email in ADMIN_EMAILS)

    if not is_admin and (not job_user_id or job_user_id != user.id):
        raise HTTPException(status_code=403, detail="Access denied. You do not own this audit.")

    return user

# -------------------------
# ⚙️ CONFIGURATION & SETUP
# -------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"
DATA_DIR = BASE_DIR / "data"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# Fallback directory if the environment variable is not set
DEFAULT_LOCAL_JOBS_DIR = Path("/Users/user/code/systemic-accessibility-analyzer/tools/jobs")
JOBS_BASE_DIR = Path(os.getenv("ANALYSIS_JOBS_BASE_DIR", str(DEFAULT_LOCAL_JOBS_DIR))).resolve()

# Load all tool-specific JSON parsers
load_adapters()

print("REGISTERED ADAPTER COUNT:", len(ADAPTERS))
print("REGISTERED ADAPTERS:", [a.__name__ for _, a in ADAPTERS])
print("REGISTERED DETECTORS:", [d.__name__ for d, _ in ADAPTERS])

app = FastAPI(
    docs_url=None, 
    redoc_url=None, 
    openapi_url=None,
)

# Mount global static assets (CSS, JS) for the dashboard
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class LearnComponentRequest(BaseModel):
    user_id: str
    pattern: str
    component: str | None = None
    confidence: float | None = 0.5
    count: int | None = 1

# -------------------------
# 📦 PYDANTIC MODELS
# -------------------------

class AnalyzeRequest(BaseModel):
    folder: str
    user_id: str | None = None

class BuildAnalysisRequest(BaseModel):
    reports_dir: str
    output_dir: str
    user_id: str | None = None  # Add this

class JobRunAnalysisRequest(BaseModel):
    jobs_base_dir: str | None = None
    reports_dir: str | None = None
    output_dir: str | None = None

class AIFixRequest(BaseModel):
    rule_id: str
    message: str
    dom_snippet: str


# -------------------------
# 🗂️ CLOUD & PATH HELPERS
# -------------------------

@app.post("/api/generate-ai-fix")
def generate_ai_fix_endpoint(
    request: AIFixRequest,
    user=Depends(verify_lifetime_subscriber),
):
    fix = get_ai_code_fix(
        rule_id=request.rule_id,
        message=request.message,
        dom_snippet=request.dom_snippet,
    )
    if not fix:
        raise HTTPException(status_code=500, detail="Could not generate AI fix.")
    return fix.model_dump()
    
def get_all_job_files(bucket_name: str, prefix: str) -> list[str]:
    """Recursively lists all file paths under a given prefix in Supabase Storage."""
    all_files = []
    try:
        items = supabase.storage.from_(bucket_name).list(prefix)
        for item in items:
            name = item.get("name")
            if not name:
                continue
            
            full_path = f"{prefix}/{name}" if prefix else name
            
            # In Supabase storage, folder entries typically have id == None
            if item.get("id") is None:
                all_files.extend(get_all_job_files(bucket_name, full_path))
            else:
                all_files.append(full_path)
    except Exception as e:
        print(f"Error listing prefix {prefix}: {e}")
    return all_files

_STATIC_ASSET_EXTS = {".css", ".js", ".png", ".jpg", ".jpeg", ".webp", ".svg", ".ico", ".woff2"}

def _cloud_response(job_id: str, relative_path: str, request: Request):
    """Downloads a file from Supabase with short retries after verifying ownership and path safety."""
    verify_job_ownership(job_id, request)

    if "api/jobs" in relative_path:
        relative_path = relative_path.split("/")[-1]
    elif "jobs/" in relative_path:
        relative_path = relative_path.split("jobs/")[-1]

    cleaned = relative_path.lstrip("/")
    if not cleaned or "\\" in cleaned or ".." in cleaned.split("/"):
        raise HTTPException(status_code=400, detail="Invalid file path.")

    normalized = posixpath.normpath(cleaned)
    if normalized in (".", "..") or normalized.startswith("../") or normalized.startswith("/"):
        raise HTTPException(status_code=400, detail="Invalid file path.")

    cloud_path = f"{job_id}/{normalized}"

    file_bytes = None
    last_error = None
    for attempt in range(3):
        try:
            file_bytes = supabase.storage.from_("reports").download(cloud_path)
            break
        except Exception as e:
            last_error = e
            if attempt < 2:
                time.sleep(0.2 * (attempt + 1))

    if file_bytes is None:
        print(f"Cloud file fetch failed for {cloud_path}: {last_error}")
        raise HTTPException(status_code=404, detail="File not found.")

    content_type, _ = mimetypes.guess_type(cloud_path)
    ext = posixpath.splitext(normalized)[1].lower()
    cache_header = "private, max-age=3600" if ext in _STATIC_ASSET_EXTS else "private, max-age=300"

    return Response(
        content=file_bytes,
        media_type=content_type or "application/octet-stream",
        headers={
            "Cache-Control": cache_header,
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "same-origin",
            "X-Frame-Options": "SAMEORIGIN",
        },
    )

def deep_purge_bucket_folder(bucket: str, path: str):
    """Recursively drills into Supabase 'folders' and deletes every single file."""
    try:
        items = supabase.storage.from_(bucket).list(path)
        if not items:
            return
            
        files_to_delete = []
        for item in items:
            if item["name"] == ".emptyFolderPlaceholder": 
                continue
                
            item_path = f"{path}/{item['name']}"
            
            if not item.get("metadata"): 
                deep_purge_bucket_folder(bucket, item_path)
            else:
                files_to_delete.append(item_path)
                
        if files_to_delete:
            supabase.storage.from_(bucket).remove(files_to_delete)
    except Exception as e:
        print(f"Warning: Failed to purge bucket path {path} - {e}")

def _resolve_base_dir(jobs_base_dir: str | None = None) -> Path:
    return Path(jobs_base_dir).resolve() if jobs_base_dir else JOBS_BASE_DIR

def _resolve_job_dirs(job_id: str, jobs_base_dir: str | None = None, reports_dir: str | None = None, output_dir: str | None = None) -> tuple[Path, Path, Path]:
    base = _resolve_base_dir(jobs_base_dir)
    job_dir = base / job_id
    resolved_reports = Path(reports_dir).resolve() if reports_dir else job_dir / "reports"
    resolved_output = Path(output_dir).resolve() if output_dir else job_dir / "analysis"
    return job_dir, resolved_reports, resolved_output

def _file_response(file_path: Path, error_detail: str) -> FileResponse:
    """Helper to serve local files securely or raise 404."""
    if not file_path.exists():
        raise HTTPException(status_code=404, detail=error_detail)
    return FileResponse(file_path)

# -------------------------
# 🧠 CORE ANALYSIS ENDPOINTS
# -------------------------

def _build_api_payload(folder: str, user_id: str = None) -> tuple[dict, list, list, dict]:
    """Runs the core ETL pipeline and generates the dashboard JSON payload."""
    inventory_check = inspect_report_inventory(folder)
    
    # 1. Load learning for this specific tenant if user_id is available
    user_learning_dict = {}
    if user_id:
        try:
            user_learning_dict = load_learning(user_id, supabase)
        except Exception as e:
            print(f"Failed to load user learning data: {e}")

    # 2. Pass both the learning dict and user_id down into the engine
    rows = process_rows(load_reports(folder), user_learning_dict, user_id=user_id)

    if not rows:
        raise HTTPException(status_code=400, detail="No violations found")

    clusters = build_clusters(rows)
    metrics = calculate_metrics(rows, clusters)

    payload = {
        "violations": len(rows),
        "pages_list": metrics["pages"],
        "pages": metrics["pages_count"],
        "shared_pattern_impact": metrics["shared_pattern_impact"],
        "design_system_impact": metrics["design_system_impact"],
        "accessibility_debt_index": metrics["accessibility_debt_index"],
        "component_heatmap": metrics["component_heatmap"],
        "design_heatmap": metrics["design_heatmap"],
        "source_counts": metrics["source_counts"],
        "wcag_levels": metrics["wcag_levels"],
        "distinct_wcag_criteria": metrics.get("distinct_wcag_criteria", 0),
        "accessibility_opportunity_score": metrics["accessibility_opportunity_score"],
        "confidence_counts": metrics.get("confidence_counts", {}),
        "issuesperpage": metrics.get("issuesperpage", {}),
        "consensus_counts": metrics.get("consensus_counts", {}),
        "component_risk": metrics.get("component_risk", {}),
        "top_fixes": metrics.get("top_fixes", []),
        "next_best_fixes": metrics.get("next_best_fixes", []),
        "next_best_fixes_summary": metrics.get("next_best_fixes_summary", {}),
        "clusters": clusters,
        "suggested_components": get_suggested_components(),
        "emerging_patterns": get_emerging_patterns(),
        "frame_issues": metrics.get("frame_issues", 0),
        "frame_pages": metrics.get("frame_pages", 0),
        "frame_pages_list": metrics.get("frame_pages_list", []),
        "problem_types": metrics.get("problem_types", {}),
        "page_inventory_check": inventory_check,
        "shared_source_rate": metrics.get("shared_source_rate", 0),
        "top5_page_concentration": metrics.get("top5_page_concentration", 0),
        "top5_pages_list": metrics.get("top5_pages_list", []),
        "tool_family_counts": metrics.get("tool_family_counts", {}),
        "tool_engine_counts": metrics.get("tool_engine_counts", {}),
        "tool_agreement_profile": metrics.get("tool_agreement_profile", {}),
        "tool_family_agreement_profile": metrics.get("tool_family_agreement_profile", {}),
        "tool_engine_agreement_profile": metrics.get("tool_engine_agreement_profile", {}),
        "rows": [
            {
                "files": r.get("files", []),
                "page": r.get("page"),
                "page_display": r.get("page_display") or humanize_page_key(r.get("page")),
                "page_group": r.get("page_group"),
                "wcag": r.get("wcag"),
                "wcag_title": r.get("wcag_title"),
                "ruleId": r.get("ruleId"),
                "rule_id": r.get("rule_id"),
                "rule_label": r.get("rule_label"),
                "wcag_level": r.get("wcag_level"),
                "wcag_level_sort": r.get("wcag_level_sort"),
                "component": r.get("component"),
                "component_group": r.get("component_group"),
                "component_display": r.get("component_display"),
                "design_system": r.get("design_system"),
                "design_system_issue": r.get("design_system_issue"),
                "issue_scope": r.get("issue_scope"),
                "issue_scope_sort": r.get("issue_scope_sort"),
                "severity": r.get("severity"),
                "severity_sort": r.get("severity_sort"),
                "message": r.get("message"),
                "source": r.get("source"),
                "pattern": r.get("pattern"),
                "display_pattern": r.get("display_pattern"),
                "pattern_parts": r.get("pattern_parts", []),
                "owner_team": r.get("owner_team"),
                "issue_rank_score": r.get("issue_rank_score"),
                "tool_count": r.get("tool_count"),
                "tool_family_count": r.get("tool_family_count"),
                "tool_families": r.get("tool_families", []),
                "tool_engine": r.get("tool_engine"),
                "tool_engine_count": r.get("tool_engine_count"),
                "tool_engines": r.get("tool_engines", []),
                "consensus": r.get("consensus") or ("verified" if (r.get("tool_family_count") or r.get("tool_count") or 1) >= 2 else "single"),
                # "consensus": r.get("consensus"),
                "confidence": r.get("confidence"),
                "dom_path": r.get("dom_path"),
                "fingerprint": r.get("fingerprint"),
                "selector": r.get("selector"),
                "dom": r.get("dom"),
            }
            for r in rows
        ],
    }
    return payload, rows, clusters, metrics

@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def landing_page(request: Request):
    """Serves the marketing landing page."""
    return templates.TemplateResponse(request=request, name="index.html", context={"request": request})
    
@app.post("/analyze")
def analyze(request: AnalyzeRequest, _=Depends(verify_internal_or_admin)):
    """Generates the raw JSON analysis payload in memory without saving to disk."""
    payload, _, _, _ = _build_api_payload(request.folder, user_id=request.user_id)
    return payload

@app.post("/export-xlsx")
def export_xlsx_report(request: AnalyzeRequest, _=Depends(verify_internal_or_admin)):
    """Generates and returns the Excel workbook."""
    _, rows, clusters, metrics = _build_api_payload(request.folder, user_id=request.user_id)
    output = Path("accessibility_analysis.xlsx")
    export_xlsx(rows, clusters, metrics, output)
    return FileResponse(output, filename="accessibility_analysis.xlsx")

@app.post("/build-analysis")
def build_analysis(request: BuildAnalysisRequest, _=Depends(verify_internal_or_admin)):
    try:
        return build_analysis_outputs(Path(request.reports_dir), Path(request.output_dir), user_id=request.user_id) # Pass request.user_id here
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

@app.post("/jobs/{job_id}/run-analysis")
def run_analysis_for_job(
    job_id: str,
    request: JobRunAnalysisRequest,
    _=Depends(verify_internal_or_admin),
):
    _validate_job_id(job_id)
    try:
        job_dir, reports_dir, output_dir = _resolve_job_dirs(
            job_id=job_id,
            jobs_base_dir=request.jobs_base_dir,
            reports_dir=request.reports_dir,
            output_dir=request.output_dir,
        )

        if not reports_dir.exists():
            raise HTTPException(status_code=404, detail=f"Reports directory not found for job {job_id}")

        user_id = None
        try:
            job_record = supabase.table("jobs").select("user_id").eq("id", job_id).execute()
            if job_record.data:
                user_id = job_record.data[0].get("user_id")
        except Exception as e:
            print(f"Warning: Could not fetch user_id for job {job_id}: {e}")

        result = build_analysis_outputs(reports_dir, output_dir, user_id=user_id)
        result["job_id"] = job_id
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

@app.get("/api/recent-jobs", include_in_schema=False)
def get_recent_jobs(_=Depends(verify_admin_user)):
    """Fetches the latest public analysis runs from the cloud database."""
    try:
        response = supabase.table("jobs").select("id, public_slug, created_at, status, dashboard_url").order("created_at", desc=True).limit(50).execute()
        return {"jobs": response.data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# -------------------------
# JOB DASHBOARD ENDPOINTS
# -------------------------

@app.get("/api/user-jobs/{user_id}")
def get_user_jobs(user_id: str, user = Depends(verify_authenticated_user)):
    """Securely fetches jobs for a specific user, ensuring users can only access their own jobs."""
    if user.id != user_id:
        raise HTTPException(status_code=403, detail="Access denied. Cannot access jobs for another user.")
    try:
        response = supabase.table("jobs").select("id, public_slug, created_at, status, dashboard_url, job_type, device_type").eq("user_id", user_id).order("created_at", desc=True).execute()
        return {"jobs": response.data}
    except Exception as e:
        return {"jobs": [], "error": str(e)}

@app.delete("/api/jobs/{job_id}")
def delete_user_job(job_id: str, user=Depends(verify_authenticated_user)):
    _validate_job_id(job_id)
    try:
        job_record = supabase.table("jobs").select("user_id").eq("id", job_id).execute()
        if not job_record.data:
            raise HTTPException(status_code=404, detail="Job not found.")
        if job_record.data[0].get("user_id") != user.id:
            raise HTTPException(status_code=403, detail="Access denied. You do not own this job.")

        deep_purge_bucket_folder("reports", job_id)
        delete_job_record(job_id)
        _JOB_OWNER_CACHE.invalidate(job_id)
        return {"status": "success"}
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error deleting job {job_id}: {e}")
        raise HTTPException(status_code=500, detail="Could not delete job.")

@app.get("/dashboard", response_class=HTMLResponse, include_in_schema=False)
def dashboard_marketing(request: Request):
    """Serves the generic live dashboard template."""
    return templates.TemplateResponse(request=request, name="hub.html", context={"request": request})

@app.get("/hub", response_class=HTMLResponse, include_in_schema=False)
def hub_page2(request: Request):
    """Serves the generic live dashboard template."""
    return templates.TemplateResponse(request=request, name="hub.html", context={"request": request})

@app.get("/hub.html", response_class=HTMLResponse, include_in_schema=False)
def hub_page(request: Request):
    """Serves the hub dashboard template directly."""
    return templates.TemplateResponse(request=request, name="hub.html", context={"request": request})

@app.get("/lifetime.html", response_class=HTMLResponse, include_in_schema=False)
def lifetime_page(request: Request):
    return templates.TemplateResponse(request=request, name="lifetime.html", context={"request": request})

# -------------------------
# COMPONENT LEARNING API
# -------------------------

@app.get("/suggested-components")
def suggested_components():
    return get_suggested_components()

# -------------------------
# DOCUMENTATION & LOGIN
# -------------------------

@app.get("/workbook_guide.html", include_in_schema=False)
def workbook_guide():
    return FileResponse(TEMPLATES_DIR / "workbook_guide.html")

@app.get("/tools_guide.html", include_in_schema=False)
def readme_overview():
    return FileResponse(TEMPLATES_DIR / "tools_guide.html")

@app.get("/dashboard_guide.html", include_in_schema=False)
def dashboard_charts_and_metrics_guide():
    return FileResponse(TEMPLATES_DIR / "dashboard_guide.html")

@app.get("/component_learning_guide.html", include_in_schema=False)
def component_learning_guide():
    return FileResponse(TEMPLATES_DIR / "component_learning_guide.html")

@app.get("/roadmap_guide.html", include_in_schema=False)
def roadmap_guide():
    return FileResponse(TEMPLATES_DIR / "roadmap_guide.html")

@app.get("/data_privacy.html", include_in_schema=False)
def data_privacy():
    return FileResponse(TEMPLATES_DIR / "data_privacy.html")

# -------------------------
# COMPONENT LEARNING API (SUPABASE BACKED)
# -------------------------

@app.get("/api/component-learning")
def get_component_learning(user_id: str, response: Response, user = Depends(verify_authenticated_user)):
    if user.id != user_id:
        raise HTTPException(status_code=403, detail="Access denied.")
    
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    try:
        db_response = supabase.table("component_knowledge").select("*").eq("user_id", user_id).execute()
        legacy_format = {}
        for row in (db_response.data or []):
            legacy_format[row["pattern"]] = {
                "count": row["count"],
                "component": row["component"],
                "confidence": row["confidence"]
            }
        return legacy_format
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

class DeleteComponentRequest(BaseModel):
    user_id: str
    pattern: str

class BulkDeleteRequest(BaseModel):
    user_id: str
    patterns: list[str]

@app.post("/api/learn-component/bulk-delete")
def bulk_delete_component_learning(request: BulkDeleteRequest, user=Depends(verify_authenticated_user)):
    if user.id != request.user_id:
        raise HTTPException(status_code=403, detail="Access denied.")

    if not request.patterns:
        return {"status": "ok", "deleted": 0}

    try:
        total_deleted = 0
        chunk_size = 100
        for i in range(0, len(request.patterns), chunk_size):
            chunk = request.patterns[i:i + chunk_size]
            res = (
                supabase.table("component_knowledge")
                .delete(count="exact")
                .eq("user_id", request.user_id)
                .in_("pattern", chunk)
                .execute()
            )
            if res.count:
                total_deleted += res.count
            elif res.data:
                total_deleted += len(res.data)

        return {"status": "ok", "message": f"Successfully deleted {total_deleted} patterns"}
    except Exception as e:
        print(f"Bulk delete failed for user {request.user_id}: {e}")
        raise HTTPException(status_code=500, detail="Could not delete patterns.")

@app.delete("/api/learn-component")
def delete_component_learning(request: DeleteComponentRequest, user = Depends(verify_authenticated_user)):
    if user.id != request.user_id:
        raise HTTPException(status_code=403, detail="Access denied.")
    try:
        supabase.table("component_knowledge") \
            .delete() \
            .eq("user_id", request.user_id) \
            .eq("pattern", request.pattern) \
            .execute()
        return {"status": "ok", "message": f"Deleted pattern {request.pattern}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/learn-component")
def update_component_learning(request: LearnComponentRequest, user = Depends(verify_authenticated_user)):
    if user.id != request.user_id:
        raise HTTPException(status_code=403, detail="Access denied.")
    try:
        data = {
            "user_id": request.user_id,
            "pattern": request.pattern,
            "component": request.component,
            "count": request.count,
            "confidence": request.confidence
        }
        
        supabase.table("component_knowledge").upsert(
            data, 
            on_conflict="user_id,pattern"
        ).execute()
        
        return {"status": "ok", "message": f"Saved {request.pattern}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
@app.get("/component_learning_inspector.html", include_in_schema=False)
def component_learning():
    return FileResponse(TEMPLATES_DIR / "component_learning_inspector.html")

@app.get("/component_learning_editor.html", include_in_schema=False)
def component_learning_editor():
    return FileResponse(TEMPLATES_DIR / "component_learning_editor.html")

@app.get("/login", response_class=HTMLResponse, include_in_schema=False)
def login_page(request: Request):
    return templates.TemplateResponse(request=request, name="login.html", context={"request": request})

@app.get("/login.html", response_class=HTMLResponse, include_in_schema=False)
def login_page2(request: Request):
    return templates.TemplateResponse(request=request, name="login.html", context={"request": request})

@app.get("/feedback", response_class=HTMLResponse, include_in_schema=False)
def feedback_page(request: Request):
    return templates.TemplateResponse(request, "feedback.html", {})

@app.get("/messages_list", response_class=HTMLResponse, include_in_schema=False)
async def messages_list_page(
    request: Request,
    page: int = Query(1, ge=1),
    _=Depends(verify_admin_user),
):
    page_size = 15
    start = (page - 1) * page_size
    end = start + page_size - 1
    
    try:
        count_resp = supabase.table("messages").select("id", count="exact").execute()
        total_count = count_resp.count if hasattr(count_resp, 'count') else len(count_resp.data or [])
        
        response = supabase.table("messages").select(
            "id, sender_name, contact_info, category, message, page_url, status, created_at"
        ).order("created_at", desc=True).range(start, end).execute()
        
        raw_messages = response.data or []
        messages = []
        
        for m in raw_messages:
            formatted_date = m.get("created_at")
            if formatted_date:
                try:
                    dt = datetime.fromisoformat(formatted_date.replace("Z", "+00:00"))
                    formatted_date = dt.strftime("%d %b %Y, %H:%M")
                except Exception:
                    pass
            
            messages.append({
                "id": m.get("id"),
                "sender_name": m.get("sender_name") or "Anonymous",
                "contact_info": m.get("contact_info") or "None provided",
                "category": m.get("category") or "General", # <-- Ensure this line is present
                "message": m.get("message"),
                "page_url": m.get("page_url") or "N/A",
                "status": m.get("status"),
                "created_at": formatted_date
            })
            
        total_pages = max(1, math.ceil(total_count / page_size))
        
        return templates.TemplateResponse(
            request, 
            "messages_list.html", 
            {
                "messages": messages,
                "page": page,
                "total_pages": total_pages,
                "total_count": total_count
            }
        )
    except Exception as e:
        print(f"Error fetching messages: {e}")
        return templates.TemplateResponse(
            request, 
            "messages_list.html", 
            {
                "messages": [], 
                "page": 1, 
                "total_pages": 1, 
                "total_count": 0
            }
        )

@app.get("/jobs-list", response_class=HTMLResponse, include_in_schema=False)
async def jobs_list_page(
    request: Request,
    page: int = Query(1, ge=1),
    _=Depends(verify_admin_user),
):
    page_size = 20
    start = (page - 1) * page_size
    end = start + page_size - 1
    
    try:
        # Fetch total count for pagination calculations
        count_response = supabase.table("jobs").select("id", count="exact").execute()
        total_count = count_response.count if hasattr(count_response, 'count') else len(count_response.data or [])
        
        # Fetch paginated jobs ordered by creation date descending
        response = supabase.table("jobs").select(
            "id, public_slug, created_at, status"
        ).order("created_at", desc=True).range(start, end).execute()
        
        raw_jobs = response.data or []
        jobs = []
        
        for job in raw_jobs:
            job_item = {
                "name": job.get("id", "Unknown Job"),
                "slug": job.get("public_slug", ""),
                "status": job.get("status", "queued"),
                "started_at": "Unknown",
                "completed_at": ""
            }
            
            raw_date = job.get("created_at")
            if raw_date:
                try:
                    dt = datetime.fromisoformat(raw_date.replace("Z", "+00:00"))
                    job_item["started_at"] = dt.strftime("%d %b %Y, %H:%M")
                except Exception:
                    job_item["started_at"] = raw_date
            
            jobs.append(job_item)
            
        total_pages = max(1, math.ceil(total_count / page_size))
        
        # Modern Starlette signature: templates.TemplateResponse(request, name, context)
        return templates.TemplateResponse(
            request, 
            "jobs_list.html", 
            {
                "jobs": jobs,
                "page": page,
                "total_pages": total_pages,
                "total_count": total_count
            }
        )
        
    except Exception as e:
        print(f"Error fetching jobs list: {e}")
        return templates.TemplateResponse(
            request, 
            "jobs_list.html", 
            {
                "jobs": [],
                "page": 1,
                "total_pages": 1,
                "total_count": 0
            }
        )
        
_BLOCKED_HOST_SUFFIXES = (".local", ".internal", ".localhost", ".lan", ".home.arpa")


def _validate_public_url(raw_url: str) -> str:
    """Ensures a target or login URL is public HTTP(S) and does not resolve to private/internal IPs."""
    url = raw_url.strip()
    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise HTTPException(status_code=422, detail=f"Invalid URL (must be http/https): {url}")

    if parsed.username or parsed.password:
        raise HTTPException(status_code=422, detail="Embedded credentials in URLs are not allowed.")

    host = parsed.hostname.lower().rstrip(".")
    if host == "localhost" or host.endswith(_BLOCKED_HOST_SUFFIXES):
        raise HTTPException(status_code=422, detail=f"Internal hostnames are not permitted: {host}")

    # Resolve all A/AAAA records and verify every target IP is globally routable
    ips_to_check = []
    try:
        ips_to_check.append(ipaddress.ip_address(host))
    except ValueError:
        try:
            addr_info = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
            ips_to_check = [ipaddress.ip_address(entry[4][0]) for entry in addr_info]
        except socket.gaierror:
            raise HTTPException(status_code=422, detail=f"Could not resolve hostname: {host}")

    if not ips_to_check:
        raise HTTPException(status_code=422, detail=f"Could not resolve hostname: {host}")

    for ip in ips_to_check:
        if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        if not ip.is_global:
            raise HTTPException(status_code=422, detail=f"Target URL resolves to a restricted address: {host}")

    return url


class StartJobRequest(BaseModel):
    user_id: str
    urls: list[str]
    tools: list[str] = []
    login_url: str | None = None
    target_site_name: str = "audit"


@app.post("/api/jobs")
def start_new_job(
    request_data: StartJobRequest,
    user=Depends(verify_authenticated_user),
):
    if user.id != request_data.user_id:
        raise HTTPException(status_code=403, detail="Access denied.")

    user_id = request_data.user_id
    raw_urls = [u.strip() for u in request_data.urls if u.strip()]
    if not raw_urls:
        raise HTTPException(status_code=422, detail="At least one URL is required.")

    user_tier = "free"
    try:
        res = supabase.from_("profiles").select("subscription_tier").eq("id", user_id).execute()
        if res.data and res.data[0].get("subscription_tier"):
            user_tier = str(res.data[0].get("subscription_tier")).strip().lower()
    except Exception as e:
        print(f"Could not fetch user tier, defaulting to free: {e}")

    is_lifetime = user_tier in ("lifetime", "founder", "pro", "enterprise")

    # Enforce URL limits BEFORE doing DNS lookups
    max_urls = 30 if is_lifetime else 5
    if len(raw_urls) > max_urls:
        raise HTTPException(
            status_code=422,
            detail=f"Maximum of {max_urls} URLs allowed for your tier (you provided {len(raw_urls)}).",
        )

    urls = [_validate_public_url(u) for u in raw_urls]
    safe_login_url = _validate_public_url(request_data.login_url) if request_data.login_url else None

    if not is_lifetime:
        existing_job = get_existing_user_job(user_id)
        if existing_job:
            old_job_id = existing_job["id"]
            purge_job_storage("reports", old_job_id)
            delete_job_record(old_job_id)
            _JOB_OWNER_CACHE.invalidate(old_job_id)

    safe_site = re.sub(r"[^a-zA-Z0-9-]+", "-", request_data.target_site_name.lower()).strip("-") or "audit"
    safe_site = safe_site[:40]

    current_time = datetime.now(timezone.utc)
    new_job_id = f"{safe_site}-{current_time.strftime('%Y%m%d-%H%M%S')}"
    new_slug = secrets.token_urlsafe(12).replace("-", "").replace("_", "")[:16]

    create_job({
        "id": new_job_id,
        "user_id": user_id,
        "public_slug": new_slug,
        "created_at": current_time.isoformat(),
        "updated_at": current_time.isoformat(),
        "status": "queued",
        "urls": urls,
        "tools": request_data.tools,
        "login_url": safe_login_url,
        "dashboard_url": f"/dashboard/{new_job_id}",
        "workbook_url": f"/workbook/{new_job_id}",
    })

    return {"status": "Job started successfully", "job_id": new_job_id}

# -------------------------------------------------------------
# CLOUD DASHBOARD & ASSET PROXY CATCH-ALLS (MUST BE AT BOTTOM)
# -------------------------------------------------------------
@app.get("/jobs/{job_id}/dashboard", include_in_schema=False)
def dashboard_for_job(job_id: str, request: Request):
    return _cloud_response(job_id, "dashboard.html", request)


@app.get("/dashboard/{job_id}", include_in_schema=False)
def redirect_dashboard_for_job(job_id: str):
    _validate_job_id(job_id)
    return RedirectResponse(url=f"/jobs/{job_id}/dashboard", status_code=307)


@app.get("/jobs/{job_id}/workbook")
@app.get("/workbook/{job_id}")
def workbook_for_job(job_id: str, request: Request):
    verify_job_ownership(job_id, request)
    try:
        signed_url_data = supabase.storage.from_("reports").create_signed_url(path=f"{job_id}/accessibility_analysis.xlsx", expires_in=60)
        return RedirectResponse(url=signed_url_data["signedURL"])
    except Exception:
        raise HTTPException(status_code=404, detail=f"Workbook not found in cloud for job {job_id}")

def _iter_spooled_file(tmp_file, chunk_size: int = 65536):
    try:
        tmp_file.seek(0)
        while True:
            chunk = tmp_file.read(chunk_size)
            if not chunk:
                break
            yield chunk
    finally:
        tmp_file.close()

@app.get("/api/jobs/{job_id}/analysis")
def get_job_analysis_json(
    job_id: str,
    request: Request,
    summary_only: bool = Query(default=False, description="Omit raw rows and clusters for a lightweight metrics payload"),
):
    """Returns the structured JSON metrics and findings for a completed job."""
    res = _cloud_response(job_id, "data/analysis.json", request)
    if not summary_only:
        return res

    data = json.loads(res.body)
    data.pop("rows", None)
    data.pop("clusters", None)
    return JSONResponse(
        content=data,
        headers={"Cache-Control": "private, max-age=300"},
    )

@app.get("/jobs/{job_id}/download")
def download_job_files(job_id: str, request: Request):
    verify_job_ownership(job_id, request)
    bucket_name = "reports"
    zip_buffer = tempfile.SpooledTemporaryFile(max_size=10 * 1024 * 1024)

    try:
        file_paths = get_all_job_files(bucket_name, job_id)
        if not file_paths:
            zip_buffer.close()
            raise HTTPException(status_code=404, detail="No files found for this job.")

        files_added = 0
        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
            for file_path in file_paths:
                try:
                    file_data = supabase.storage.from_(bucket_name).download(file_path)
                    if file_data:
                        arcname = file_path.removeprefix(f"{job_id}/").lstrip("/") or os.path.basename(file_path)
                        zip_file.writestr(arcname, file_data)
                        files_added += 1
                except Exception as file_err:
                    print(f"Failed to download individual file {file_path}: {file_err}")

        if files_added == 0:
            zip_buffer.close()
            raise HTTPException(status_code=404, detail="Found job files, but failed to download any of their contents.")

        return StreamingResponse(
            _iter_spooled_file(zip_buffer),
            media_type="application/zip",
            headers={"Content-Disposition": f"attachment; filename=accessibility-audit-{job_id}.zip"},
        )
    except HTTPException:
        raise
    except Exception as e:
        zip_buffer.close()
        print(f"Critical error generating zip for job {job_id}: {e}")
        raise HTTPException(status_code=500, detail="Could not generate report archive.")

@app.get("/openapi.json", include_in_schema=False)
async def get_open_api_endpoint(user=Depends(verify_lifetime_subscriber)):
    return app.openapi()

@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html(user=Depends(verify_lifetime_subscriber)) -> HTMLResponse:
    swagger_response = get_swagger_ui_html(
        openapi_url="/openapi.json",
        title=f"{app.title} - API Docs",
    )
    html_content = swagger_response.body.decode("utf-8")

    custom_banner_script = r"""
    <script>
    window.addEventListener('load', function() {
        setTimeout(function() {
            function getSupabaseToken() {
                for (let i = 0; i < localStorage.length; i++) {
                    const key = localStorage.key(i);
                    if (key && key.startsWith('sb-') && key.endsWith('-auth-token')) {
                        try {
                            const data = JSON.parse(localStorage.getItem(key));
                            if (data && data.access_token) {
                                return data.access_token;
                            }
                        } catch (e) {}
                    }
                }
                return null;
            }

            const token = getSupabaseToken();
            const swaggerEl = document.querySelector('.swagger-ui');
            if (!swaggerEl) return;

            const cardWrapper = document.createElement('div');
            cardWrapper.style.cssText = 'padding: 20px; background: #f8fafc; border-bottom: 1px solid #e2e8f0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;';

            cardWrapper.innerHTML = `
                <div style="max-width: 800px; margin: 0 auto; background: white; border: 1px solid #e2e8f0; border-radius: 12px; padding: 20px; box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.05);">
                    <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px;">
                        <div>
                            <h2 style="margin: 0; font-size: 16px; font-weight: 600; color: #111827;">Active API Access Token</h2>
                            <p style="margin: 4px 0 0 0; font-size: 13px; color: #4b5563;">Use this token with the Authorize button below to authenticate requests against protected endpoints.</p>
                        </div>
                        <span style="background: #ecfdf5; color: #047857; border: 1px solid #a7f3d0; padding: 2px 8px; font-size: 11px; font-weight: 600; border-radius: 6px;">Lifetime Tier</span>
                    </div>
                    <div style="display: flex; gap: 8px; margin-top: 12px; align-items: center;">
                        <label for="swagger-active-token" style="position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0,0,0,0); border: 0;">Active API Access Token</label>
                        <input type="password" id="swagger-active-token" readonly style="flex-grow: 1; padding: 8px 12px; font-size: 13px; border: 1px solid #d1d5db; border-radius: 6px; background: #f9fafb; color: #374151;" />
                        <button type="button" id="copy-token-btn" style="padding: 8px 16px; font-size: 13px; font-weight: 600; color: #374151; background: #ffffff; border: 1px solid #d1d5db; border-radius: 6px; cursor: pointer;">
                            Copy
                        </button>
                    </div>
                </div>
            `;

            swaggerEl.prepend(cardWrapper);

            const input = document.getElementById('swagger-active-token');
            const copyBtn = document.getElementById('copy-token-btn');

            if (token) {
                input.value = token;
                copyBtn.addEventListener('click', async function() {
                    try {
                        await navigator.clipboard.writeText(input.value);
                        copyBtn.textContent = 'Copied!';
                        setTimeout(() => { copyBtn.textContent = 'Copy'; }, 2000);
                    } catch (err) {
                        copyBtn.textContent = 'Copy failed';
                        setTimeout(() => { copyBtn.textContent = 'Copy'; }, 2000);
                    }
                });
            } else {
                input.type = 'text';
                input.value = 'Log in via the Hub to generate a session token';
                copyBtn.disabled = true;
                copyBtn.style.opacity = '0.5';
                copyBtn.style.cursor = 'not-allowed';
            }
        }, 500);
    });
    </script>
    </body>
    """

    modified_html = html_content.replace("</body>", custom_banner_script)
    return HTMLResponse(
        content=modified_html,
        headers={"Cache-Control": "no-store"},
    )

@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    """Intercepts the browser's automatic favicon request."""
    favicon_path = STATIC_DIR / "favicon.ico"
    if favicon_path.exists():
        return FileResponse(favicon_path)
    return Response(status_code=204)

@app.middleware("http")
async def enforce_canonical_domain(request: Request, call_next):
    path = request.url.path.lower()

    # 1. Strict root-level or exact-extension bot triggers to prevent false positives on subroutes
    exact_file_triggers = {".env", ".git", ".svn", ".aws", "web.config", ".sql", ".bak", "config.json", "composer.json", "xmlrpc.php", "phpmyadmin", "pma", "adminer", "cpanel", "cgi-bin"}
    
    path_segments = [seg for seg in path.split("/") if seg]
    
    # Check if a targeted sensitive file/folder is hit at the root level
    is_bot_probe = any(
        path.endswith(trigger) or (path_segments and path_segments[0] == trigger.strip("/"))
        for trigger in exact_file_triggers
    )
    
    # Check for broad CMS/PHP probes safely
    if not is_bot_probe:
        cms_probes = ["wp-", "wordpress", "wlwmanifest", "drupal", "joomla", "magento"]
        # Only trigger if it matches the start of a segment rather than deep inside an app route
        is_bot_probe = any(any(seg.startswith(probe) for probe in cms_probes) for seg in path_segments)

    if is_bot_probe:
        return Response(content="Not Found", status_code=400)

    # 2. Your existing canonical domain redirect logic
    aliases = [
        "www.accessibilityreview.co.uk",
        "triumphant-hope-production-dffb.up.railway.app",
    ]

    if request.url.hostname in aliases:
        target_url = request.url.replace(hostname="accessibilityreview.co.uk")
        return RedirectResponse(url=str(target_url), status_code=301)

    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    if request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https":
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response

# 1. Public Submission Endpoint (called via form POST or fetch)
@app.post("/api/submit-message")
async def submit_message(
    request: Request,
    message: str = Form(..., max_length=5000),
    sender_name: str = Form(default="Anonymous", max_length=120),
    sender_email: str = Form(default="", max_length=254),
    category: str = Form(default="General", max_length=60),
):
    if not sender_email:
        sender_email = "authenticated_user@system"

    if sender_name == "Anonymous" and "@" in sender_email:
        sender_name = sender_email.split("@")[0]

    try:
        supabase.table("messages").insert({
            "sender_name": sender_name,
            "sender_email": sender_email,
            "contact_info": sender_email,
            "category": category,
            "message": message,
            "page_url": str(request.url),
            "status": "unread",
        }).execute()

        # Only allow same-origin relative redirects
        raw_referer = request.headers.get("referer", "/")
        parsed = urlparse(raw_referer)
        allowed_hosts = {"", "accessibilityreview.co.uk", "www.accessibilityreview.co.uk", "localhost"}
        safe_path = parsed.path if (parsed.hostname or "") in allowed_hosts and parsed.path.startswith("/") else "/"
        return RedirectResponse(url=f"{safe_path}?submitted=true", status_code=303)
    except Exception as e:
        print(f"Error saving message: {e}")
        raise HTTPException(status_code=500, detail="Could not save message.")


@app.get("/admin/messages", response_class=HTMLResponse, include_in_schema=False)
async def view_messages(
    request: Request,
    page: int = Query(1, ge=1),
    _=Depends(verify_admin_user),
):
    page_size = 15
    start = (page - 1) * page_size
    end = start + page_size - 1
    
    try:
        count_resp = supabase.table("messages").select("id", count="exact").execute()
        total_count = count_resp.count if hasattr(count_resp, 'count') else len(count_resp.data or [])
        
        # 1. Add "category" to the Supabase select query string
        response = supabase.table("messages").select(
            "id, sender_name, contact_info, category, message, page_url, status, created_at"
        ).order("created_at", desc=True).range(start, end).execute()
        
        raw_messages = response.data or []
        messages = []
        
        for m in raw_messages:
            formatted_date = m.get("created_at")
            if formatted_date:
                try:
                    dt = datetime.fromisoformat(formatted_date.replace("Z", "+00:00"))
                    formatted_date = dt.strftime("%d %b %Y, %H:%M")
                except Exception:
                    pass
            
            messages.append({
                "id": m.get("id"),
                "sender_name": m.get("sender_name") or "Anonymous",
                "contact_info": m.get("contact_info") or "None provided",
                "category": m.get("category") or "General", # 2. Map category correctly here
                "message": m.get("message"),
                "page_url": m.get("page_url") or "N/A",
                "status": m.get("status"),
                "created_at": formatted_date
            })
            
        total_pages = max(1, math.ceil(total_count / page_size))
        
        return templates.TemplateResponse(
            request, 
            "messages_list.html", 
            {
                "messages": messages,
                "page": page,
                "total_pages": total_pages,
                "total_count": total_count
            }
        )
    except Exception as e:
        print(f"Error fetching messages: {e}")
        return templates.TemplateResponse(
            request, 
            "messages_list.html", 
            {
                "messages": [], "page": 1, "total_pages": 1, "total_count": 0
            }
        )

@app.get("/jobs/{job_id}/{file_path:path}")
def proxy_jobs_prefixed_assets(job_id: str, file_path: str, request: Request):
    return _cloud_response(job_id, file_path, request)


@app.get("/{job_id}/{file_path:path}")
def proxy_root_assets(job_id: str, file_path: str, request: Request):
    return _cloud_response(job_id, file_path, request)