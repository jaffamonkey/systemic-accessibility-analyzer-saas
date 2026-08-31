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
from pathlib import Path
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException, Request, APIRouter, HTTPException, Depends
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse

# 1. A bulletproof way to get the absolute path to the project root
project_root = str(Path(__file__).resolve().parent.parent.parent)

# 2. Force Python to check the root directory first
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# 3. The fully corrected import (notice the .service. in the middle!)
from tools.service.job_db import get_existing_user_job, purge_job_storage, delete_job_record, create_job

from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from analyzer.adapters import load_adapters
from analyzer.analyzer.component_detector import get_emerging_patterns
from analyzer.analyzer.component_learning import LEARNING, load_learning, save_learning
from analyzer.exports.xlsx_exporter import export_xlsx
from analyzer.services.analysis_runner import build_analysis_outputs
from analyzer.services.bi_fields import humanize_page_key
from analyzer.services.cluster_engine import build_clusters
from analyzer.services.metrics_engine import calculate_metrics, get_suggested_components
from analyzer.services.processing_engine import process_rows
from analyzer.services.report_loader import load_reports, inspect_report_inventory
from dotenv import load_dotenv
from supabase import create_client, Client
from fastapi.responses import RedirectResponse
from fastapi import Response
import mimetypes

def _cloud_response(job_id: str, relative_path: str):
    """Downloads a file from Supabase into memory and serves it directly to the browser."""
    cloud_path = f"{job_id}/{relative_path}"
    
    try:
        # Download the raw bytes from the cloud bucket
        file_bytes = supabase.storage.from_("reports").download(cloud_path)
        
        # Guess the correct file type (HTML, JSON, PNG, etc.)
        content_type, _ = mimetypes.guess_type(cloud_path)
        
        return Response(
            content=file_bytes, 
            media_type=content_type or "application/octet-stream"
        )
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Cloud file not found: {cloud_path}")

# Load environment variables
load_dotenv()

# Initialize Supabase client
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_KEY")
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# -------------------------
# ⚙️ CONFIGURATION & SETUP
# -------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


# Fallback directory if the environment variable is not set
DEFAULT_LOCAL_JOBS_DIR = Path(
    "/Users/user/code/systemic-accessibility-analyzer/tools/jobs"
)
JOBS_BASE_DIR = Path(
    os.getenv("ANALYSIS_JOBS_BASE_DIR", str(DEFAULT_LOCAL_JOBS_DIR))
).resolve()

# Load all tool-specific JSON parsers
load_adapters()

from analyzer.adapters.registry import ADAPTERS
print("REGISTERED ADAPTER COUNT:", len(ADAPTERS))
print("REGISTERED ADAPTERS:", [a.__name__ for _, a in ADAPTERS])
print("REGISTERED DETECTORS:", [d.__name__ for d, _ in ADAPTERS])

app = FastAPI()

# Mount global static assets (CSS, JS) for the dashboard
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


# -------------------------
# 📦 PYDANTIC MODELS
# -------------------------

class LearnComponentRequest(BaseModel):
    pattern: str
    component: str

class AnalyzeRequest(BaseModel):
    folder: str

class BuildAnalysisRequest(BaseModel):
    reports_dir: str
    output_dir: str

class JobRunAnalysisRequest(BaseModel):
    jobs_base_dir: str | None = None
    reports_dir: str | None = None
    output_dir: str | None = None


def deep_purge_bucket_folder(bucket: str, path: str):
    """Recursively drills into Supabase 'folders' and deletes every single file."""
    try:
        items = supabase.storage.from_(bucket).list(path)
        if not items:
            return
            
        files_to_delete = []
        for item in items:
            # Skip hidden Supabase placeholders
            if item["name"] == ".emptyFolderPlaceholder": 
                continue
                
            item_path = f"{path}/{item['name']}"
            
            # In Supabase, if metadata is missing, it's a sub-directory! Time to recurse.
            if not item.get("metadata"): 
                deep_purge_bucket_folder(bucket, item_path)
            else:
                files_to_delete.append(item_path)
                
        # Batch delete all the actual files found at this specific level
        if files_to_delete:
            supabase.storage.from_(bucket).remove(files_to_delete)
    except Exception as e:
        print(f"Warning: Failed to purge bucket path {path} - {e}")

# -------------------------
# 🗂️ PATH RESOLUTION HELPERS
# -------------------------

def _resolve_base_dir(jobs_base_dir: str | None = None) -> Path:
    return Path(jobs_base_dir).resolve() if jobs_base_dir else JOBS_BASE_DIR

def _resolve_job_dirs(
    job_id: str,
    jobs_base_dir: str | None = None,
    reports_dir: str | None = None,
    output_dir: str | None = None,
) -> tuple[Path, Path, Path]:
    base = _resolve_base_dir(jobs_base_dir)
    job_dir = base / job_id
    resolved_reports = Path(reports_dir).resolve() if reports_dir else job_dir / "reports"
    resolved_output = Path(output_dir).resolve() if output_dir else job_dir / "analysis"
    return job_dir, resolved_reports, resolved_output

def _resolve_analysis_dir(
    job_id: str,
    jobs_base_dir: str | None = None,
    analysis_dir: str | None = None,
) -> Path:
    base = _resolve_base_dir(jobs_base_dir)
    return Path(analysis_dir).resolve() if analysis_dir else (base / job_id / "analysis")

def _json_file(path: Path, not_found_message: str):
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail=not_found_message)
    return json.loads(path.read_text(encoding="utf-8"))

def _file_response(path: Path, not_found_message: str, filename: str | None = None):
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail=not_found_message)
    return FileResponse(path, filename=filename)


# -------------------------
# 🧠 CORE ANALYSIS ENDPOINTS
# -------------------------

def _build_api_payload(folder: str) -> tuple[dict, list, list, dict]:
    """Runs the core ETL pipeline and generates the dashboard JSON payload."""
    inventory_check = inspect_report_inventory(folder)
    rows = process_rows(load_reports(folder))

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
        "confidence_counts": metrics["confidence_counts"],
        "issuesperpage": metrics["issuesperpage"],
        "consensus_counts": metrics["consensus_counts"],
        "component_risk": metrics["component_risk"],
        "top_fixes": metrics["top_fixes"],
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
                "consensus": r.get("consensus"),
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

@app.get("/", response_class=HTMLResponse)
def landing_page(request: Request):
    """Serves the marketing landing page."""
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"request": request}
    )
    
@app.post("/analyze")
def analyze(request: AnalyzeRequest):
    """Generates the raw JSON analysis payload in memory without saving to disk."""
    payload, _, _, _ = _build_api_payload(request.folder)
    return payload

@app.post("/export-xlsx")
def export_xlsx_report(request: AnalyzeRequest):
    """Generates and returns the Excel workbook."""
    _, rows, clusters, metrics = _build_api_payload(request.folder)
    output = Path("accessibility_analysis.xlsx")
    export_xlsx(rows, clusters, metrics, output)
    return FileResponse(output, filename="accessibility_analysis.xlsx")

@app.post("/build-analysis")
def build_analysis(request: BuildAnalysisRequest):
    """Triggers the full pipeline, saving all artifacts (JSON, HTML, XLSX) to the output dir."""
    try:
        return build_analysis_outputs(Path(request.reports_dir), Path(request.output_dir))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

@app.post("/jobs/{job_id}/run-analysis")
def run_analysis_for_job(job_id: str, request: JobRunAnalysisRequest):
    """Runs the pipeline for a specific Job ID, managed by the Auth Service."""
    try:
        job_dir, reports_dir, output_dir = _resolve_job_dirs(
            job_id=job_id,
            jobs_base_dir=request.jobs_base_dir,
            reports_dir=request.reports_dir,
            output_dir=request.output_dir,
        )

        if not reports_dir.exists():
            raise HTTPException(
                status_code=404,
                detail=f"Reports directory not found for job {job_id}: {reports_dir}",
            )

        result = build_analysis_outputs(reports_dir, output_dir)

        result["job_id"] = job_id
        result["job_dir"] = str(job_dir)
        result["reports_dir"] = str(reports_dir)
        result["output_dir"] = str(output_dir)
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

@app.get("/api/recent-jobs")
def get_recent_jobs():
    """Fetches the latest public analysis runs from the cloud database."""
    try:
        # Ask Supabase for the 50 most recent jobs, ordered newest first
        response = supabase.table("jobs").select(
            "id, public_slug, created_at, status, dashboard_url"
        ).order("created_at", desc=True).limit(50).execute()
        
        return {"jobs": response.data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# -------------------------
# 📊 JOB DASHBOARD ENDPOINTS
# -------------------------

@app.get("/api/user-jobs/{user_id}")
def get_user_jobs(user_id: str):
    """Securely fetches jobs for a specific user using the admin service key."""
    try:
        response = supabase.table("jobs").select(
            "id, public_slug, created_at, status, dashboard_url"
        ).eq("user_id", user_id).order("created_at", desc=True).execute()
        return {"jobs": response.data}
    except Exception as e:
        return {"jobs": [], "error": str(e)}

@app.delete("/api/jobs/{job_id}")
def delete_user_job(job_id: str):
    """Securely deletes a job and its cloud files using the admin service key."""
    try:
        # These functions are already imported at the top of your file!
        deep_purge_bucket_folder("reports", job_id)
        delete_job_record(job_id)
        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/{job_id}/analysis-status")
def analysis_status(job_id: str, jobs_base_dir: str | None = None, analysis_dir: str | None = None):
    resolved_analysis_dir = _resolve_analysis_dir(job_id, jobs_base_dir, analysis_dir)
    status_path = resolved_analysis_dir / "analysis_status.json"
    return _json_file(status_path, f"No analysis_status.json found for job {job_id}")

@app.get("/{job_id}/dashboard")
def dashboard_for_job(job_id: str):
    # Fetch the main dashboard HTML directly from the cloud
    return _cloud_response(job_id, "dashboard.html")

@app.get("/{job_id}/workbook")
def workbook_for_job(job_id: str):
    # 1. Define where the file lives in the cloud bucket
    cloud_workbook_path = f"{job_id}/accessibility_analysis.xlsx"
    
    try:
        # 2. Ask Supabase for a secure, 60-second temporary download link
        signed_url_data = supabase.storage.from_("reports").create_signed_url(
            path=cloud_workbook_path, 
            expires_in=60
        )
        
        # 3. Redirect the user's browser straight to the cloud file!
        return RedirectResponse(url=signed_url_data["signedURL"])
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Workbook not found in cloud for job {job_id}")

@app.get("/{job_id}/analysis-data")
def analysis_data_for_job(job_id: str, jobs_base_dir: str | None = None, analysis_dir: str | None = None):
    resolved_analysis_dir = _resolve_analysis_dir(job_id, jobs_base_dir, analysis_dir)
    data_path = resolved_analysis_dir / "data" / "analysis.json"
    return _json_file(data_path, f"No analysis data found for job {job_id}")

@app.get("/{job_id}/site_preview.html")
def site_preview_for_job(job_id: str, jobs_base_dir: str | None = None, analysis_dir: str | None = None):
    resolved_analysis_dir = _resolve_analysis_dir(job_id, jobs_base_dir, analysis_dir)
    preview_path = resolved_analysis_dir / "site_preview.html"
    return _file_response(preview_path, f"No site preview found for job {job_id}")

@app.get("/{job_id}/virtual_screenreader.html")
def virtual_screenreader_for_job(job_id: str, jobs_base_dir: str | None = None, analysis_dir: str | None = None):
    resolved_analysis_dir = _resolve_analysis_dir(job_id, jobs_base_dir, analysis_dir)
    preview_path = resolved_analysis_dir / "virtual_screenreader.html"
    return _file_response(preview_path, f"No virtual screenreader page found for job {job_id}")

@app.get("/{job_id}/tab_map.html")
def tab_map_for_job(job_id: str, jobs_base_dir: str | None = None, analysis_dir: str | None = None):
    resolved_analysis_dir = _resolve_analysis_dir(job_id, jobs_base_dir, analysis_dir)
    preview_path = resolved_analysis_dir / "tab_map.html"
    return _file_response(preview_path, f"No tab map page found for job {job_id}")

@app.get("/{job_id}/contrast_report.html")
def contrast_report_for_job(job_id: str, jobs_base_dir: str | None = None, analysis_dir: str | None = None):
    resolved_analysis_dir = _resolve_analysis_dir(job_id, jobs_base_dir, analysis_dir)
    preview_path = resolved_analysis_dir / "contrast_report.html"
    return _file_response(preview_path, f"No Color contrast page found for job {job_id}")

@app.get("/{job_id}/colorblind_report.html")
def colorblind_report_for_job(job_id: str, jobs_base_dir: str | None = None, analysis_dir: str | None = None):
    resolved_analysis_dir = _resolve_analysis_dir(job_id, jobs_base_dir, analysis_dir)
    preview_path = resolved_analysis_dir / "colorblind_report.html"
    return _file_response(preview_path, f"No colorblind report found for job {job_id}")

@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request):
    """Serves the generic live dashboard template."""
    return templates.TemplateResponse(
        request=request,
        name="hub.html",
        context={"request": request}
    )

# -------------------------
# 🖼️ STATIC ASSET ENDPOINTS
# -------------------------

@app.get("/{job_id}/static/{asset_path:path}")
def job_dashboard_static(job_id: str, asset_path: str, jobs_base_dir: str | None = None, analysis_dir: str | None = None):
    resolved_analysis_dir = _resolve_analysis_dir(job_id, jobs_base_dir, analysis_dir)
    asset_file = resolved_analysis_dir / "static" / asset_path
    return _file_response(asset_file, f"Static asset not found for job {job_id}: {asset_path}")

@app.get("/{job_id}/data/{data_path:path}")
def job_dashboard_data(job_id: str, data_path: str):
    # Fetch the underlying analysis.json data from the cloud
    return _cloud_response(job_id, f"data/{data_path}")

@app.get("/{job_id}/reports/visual-preview/{asset_path:path}")
def job_visual_preview_assets(job_id: str, asset_path: str, jobs_base_dir: str | None = None, analysis_dir: str | None = None):
    base = _resolve_base_dir(jobs_base_dir)
    asset_file = base / job_id / "reports" / "visual-preview" / asset_path
    return _file_response(asset_file, f"Visual preview asset not found for job {job_id}: {asset_path}")

@app.get("/{job_id}/virtual-screenreader/{asset_path:path}")
def job_virtual_screenreader_assets(job_id: str, asset_path: str, jobs_base_dir: str | None = None, analysis_dir: str | None = None):
    resolved_analysis_dir = _resolve_analysis_dir(job_id, jobs_base_dir, analysis_dir)
    asset_file = resolved_analysis_dir / "virtual-screenreader" / asset_path
    return _file_response(asset_file, f"Virtual screenreader asset not found for job {job_id}: {asset_path}")

@app.get("/{job_id}/tab-map/{asset_path:path}")
def job_tab_map_assets(job_id: str, asset_path: str, jobs_base_dir: str | None = None, analysis_dir: str | None = None):
    resolved_analysis_dir = _resolve_analysis_dir(job_id, jobs_base_dir, analysis_dir)
    asset_file = resolved_analysis_dir / "tab-map" / asset_path
    return _file_response(asset_file, f"Tab map asset not found for job {job_id}: {asset_path}")

@app.get("/{job_id}/contrast/{asset_path:path}")
def job_contrast_assets(job_id: str, asset_path: str, jobs_base_dir: str | None = None, analysis_dir: str | None = None):
    resolved_analysis_dir = _resolve_analysis_dir(job_id, jobs_base_dir, analysis_dir)
    asset_file = resolved_analysis_dir / "contrast" / asset_path
    return _file_response(asset_file, f"Contrast asset not found for job {job_id}: {asset_path}")

@app.get("/{job_id}/colorblind-checker/{asset_path:path}")
def job_colorblind_assets(job_id: str, asset_path: str, jobs_base_dir: str | None = None, analysis_dir: str | None = None):
    resolved_analysis_dir = _resolve_analysis_dir(job_id, jobs_base_dir, analysis_dir)
    asset_file = resolved_analysis_dir / "colorblind-checker" / asset_path
    return _file_response(asset_file, f"Colorblind asset not found for job {job_id}: {asset_path}")

# -------------------------
# 🤖 COMPONENT LEARNING API
# -------------------------

@app.post("/learn-component")
def learn_component(request: LearnComponentRequest):
    """Allows the UI to manually categorize unrecognized DOM patterns."""
    pattern = request.pattern
    component = request.component

    if pattern not in LEARNING:
        LEARNING[pattern] = {"count": 0, "component": component}
    else:
        LEARNING[pattern]["component"] = component

    save_learning(LEARNING)
    LEARNING.clear()
    LEARNING.update(load_learning())
    return {"status": "ok"}

@app.get("/suggested-components")
def suggested_components():
    return get_suggested_components()

@app.get("/learned-components")
def get_learned_components():
    components = {
        data.get("component")
        for data in LEARNING.values()
        if data.get("component") and data.get("component") != "other"
    }
    return sorted(components)


# -------------------------
# 📘 DOCUMENTATION ENDPOINTS
# -------------------------

@app.get("/workbook_guide.html")
def workbook_guide():
    return FileResponse(TEMPLATES_DIR / "workbook_guide.html")

@app.get("/readme_overview.html")
def readme_overview():
    return FileResponse(TEMPLATES_DIR / "readme_overview.html")

@app.get("/dashboard_guide.html")
def dashboard_charts_and_metrics_guide():
    return FileResponse(TEMPLATES_DIR / "dashboard_guide.html")

# -------------------------
# 📘 LOGIN ENDPOINTS
# -------------------------

@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    """Serves the Supabase authentication login page."""
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"request": request}
    )

# @app.get("/report/{public_id}", response_class=HTMLResponse)
# def public_report(request: Request, public_id: str):
#     # 1. Fetch job details from PostgreSQL using the public_id
#     # 2. Fetch the manifest JSON from the Supabase bucket
#     return templates.TemplateResponse(
#         request=request,
#         name="public_report.html",
#         context={"request": request, "report_data": fetched_data}
#     )

# --- HELPER FUNCTION ---
def get_recent_jobs_data():
    """Fetches and formats jobs from Supabase so we don't repeat code."""
    try:
        response = supabase.table("jobs").select(
            "id, public_slug, created_at, status"
        ).order("created_at", desc=True).limit(50).execute()
        
        recent_jobs = response.data or []
        
        for job in recent_jobs:
            job["name"] = job.get("id", "Unknown Job")
            job["slug"] = job.get("public_slug", "")
            job["status"] = job.get("status", "queued")
            
            raw_date = job.get("created_at")
            if raw_date:
                try:
                    dt = datetime.fromisoformat(raw_date.replace("Z", "+00:00"))
                    job["started_at"] = dt.strftime("%d %b %Y, %H:%M")
                except Exception:
                    job["started_at"] = raw_date 
            else:
                job["started_at"] = "Unknown"
                
            job["completed_at"] = ""
            
        return recent_jobs
    except Exception as e:
        print(f"Error fetching public jobs: {e}")
        return []

# --- 1. THE VISUAL WEBPAGE (For the Browser) ---
@app.get("/jobslist", response_class=HTMLResponse)
async def jobs_view_html(request: Request):
    recent_jobs = get_recent_jobs_data()
    return templates.TemplateResponse(
        request=request,
        name="jobs_list.html",
        context={
            "request": request, 
            "jobs": recent_jobs
        }
    )

# --- 2. THE JSON DATA API (For your JavaScript fetch command) ---
@app.get("/jobs-list")
async def jobs_data_json():
    recent_jobs = get_recent_jobs_data()
    return {"jobs": recent_jobs}

@app.post("/api/jobs")
async def start_new_job(request_data: dict):
    user_id = request_data.get("user_id")
    
    if not user_id:
        return {"error": "user_id is required to start a job"}
    
    # 1. Enforce FIFO Quota
    existing_job = get_existing_user_job(user_id)
    if existing_job:
        old_job_id = existing_job["id"]
        purge_job_storage("reports", old_job_id)
        delete_job_record(old_job_id)
        print(f"Purged storage and database for old job: {old_job_id}")

    # 2. Generate required dynamic fields
    current_time = datetime.now(timezone.utc)
    iso_time = current_time.isoformat()
    
    # Generate the readable ID / Job Name (e.g., "target-20260829-153022")
    # You might want to pull the target site name dynamically from request_data
    target_site = request_data.get("target_site_name", "audit") 
    timestamp_str = current_time.strftime("%Y%m%d-%H%M%S")
    new_job_id = f"{target_site}-{timestamp_str}"
    
    # Generate a random 16-character alphanumeric slug for the public URL
    new_slug = secrets.token_urlsafe(12).replace('-', '').replace('_', '')[:16]

    # 3. Build the full payload for db.py
    # Note: db.py expects "urls" and "tools", which it maps to urls_json and tools_json
    create_job({
        "id": new_job_id,
        "user_id": user_id,
        "public_slug": new_slug,
        "created_at": iso_time,
        "updated_at": iso_time,
        "status": "queued",
        "urls": request_data.get("urls", []),
        "tools": request_data.get("tools", []),
        "job_config_path": None,
        "login_url": request_data.get("login_url"),
        "dashboard_url": f"/dashboard/{new_job_id}",
        "workbook_url": f"/workbook/{new_job_id}",
        "summary_path": None,
        "error_message": None
    })
    
    # 4. Trigger Playwright runner here using new_job_id...
    
    return {"status": "Job started successfully", "job_id": new_job_id}

@app.get("/{job_id}/{file_path:path}")
def proxy_root_assets(job_id: str, file_path: str):
    """Catches requests like /job_id/static/styles.css and proxies them from Supabase"""
    return _cloud_response(job_id, file_path)

# @app.get("/{job_id}/{file_path:path}")
# async def proxy_report_assets(job_id: str, file_path: str):
#     """
#     Proxies static assets (CSS, JS, images, etc.) from Supabase 
#     while keeping the URLs white-labeled under our domain.
#     """
#     try:
#         cloud_path = f"{job_id}/{file_path}"
#         file_data = supabase.storage.from_("reports").download(cloud_path)
        
#         content_type, _ = mimetypes.guess_type(file_path)
#         if not content_type:
#             content_type = "application/octet-stream"
            
#         return Response(content=file_data, media_type=content_type)
        
#     except Exception as e:
#         print(f"Proxy Error for {cloud_path}: {e}")
#         return Response(content="Asset not found", status_code=404)