"""
Analysis Runner & Orchestrator

This module serves as the primary controller for the Analysis Service. 
It takes a directory of raw JSON reports, passes them through the ETL 
pipeline (Extraction, Transformation, Deduplication, and Metrics generation), 
and exports the final artifacts (Analysis JSON, Excel Workbook, and the 
static HTML Dashboard) into an output directory.
"""

from __future__ import annotations
from pathlib import Path
import json
import shutil
import os

from supabase import create_client, Client

from analyzer.adapters import load_adapters
from analyzer.services.report_loader import load_reports, inspect_report_inventory
from analyzer.services.processing_engine import process_rows
from analyzer.services.cluster_engine import build_clusters
from analyzer.services.metrics_engine import calculate_metrics, get_suggested_components
from analyzer.analyzer.component_detector import get_emerging_patterns
from analyzer.services.bi_fields import humanize_page_key
from analyzer.analyzer.component_learning import load_learning, save_learning

# Initialize Supabase
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_KEY")
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# Gracefully handle the Excel exporter in case openpyxl isn't installed
try:
    from analyzer.exports.xlsx_exporter import export_xlsx
except ImportError:
    export_xlsx = None

ROOT = Path(__file__).resolve().parent.parent

# -------------------------
# 🗂️ FILE SYSTEM HELPERS
# -------------------------

def _copy_tree(src: Path, dst: Path) -> None:
    if not src.exists():
        return
    dst.mkdir(parents=True, exist_ok=True)
    for item in src.iterdir():
        if item.is_dir():
            shutil.copytree(item, dst / item.name, dirs_exist_ok=True)
        else:
            shutil.copy2(item, dst / item.name)


def _copy_optional_tree(src: Path, dst: Path) -> None:
    if src.exists():
        _copy_tree(src, dst)


def _infer_job_id_from_reports_dir(reports_dir: Path) -> str | None:
    parts = reports_dir.resolve().parts
    try:
        jobs_index = parts.index("jobs")
        return parts[jobs_index + 1]
    except (ValueError, IndexError):
        return None


def friendly_pattern(pattern: str) -> str:
    return pattern.replace("_", " ")[:50]


# -------------------------
# 🚀 MAIN PIPELINE ORCHESTRATOR
# -------------------------

def build_analysis_outputs(reports_dir: Path, output_dir: Path, user_id: str = None) -> dict:
    reports_dir = Path(reports_dir).resolve()
    output_dir = Path(output_dir).resolve()
    
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "data").mkdir(parents=True, exist_ok=True)

    # --- Auto-resolve missing user_id from the job path ---
    if not user_id:
        job_id = _infer_job_id_from_reports_dir(reports_dir)
        if job_id:
            try:
                res = supabase.table("jobs").select("user_id").eq("id", job_id).execute()
                if res.data:
                    user_id = res.data[0].get("user_id")
            except Exception as e:
                print(f"Warning: Could not auto-resolve user_id for job {job_id}: {e}")

    print(f"DEBUG: Hooked up user_id for learning sync -> {user_id}")
    
    job_dir = reports_dir.parent

    # In analysis_runner.py, ensure it checks the path handed down by the runner/worker
    config_path = job_dir / "config.json"  # Match Celery's output filename
    if not config_path.exists():
        config_path = job_dir / "incoming_job_config.json" # Fallback for local CLI runs

    target_wcag_level = "AA"
    if config_path.exists():
        try:
            config_data = json.loads(config_path.read_text(encoding="utf-8"))
            target_wcag_level = config_data.get("target_wcag_level", "AA").upper()
        except Exception as e:
            print(f"Warning: Could not read target_wcag_level: {e}")

    print("DEBUG LOADED TARGET LEVEL:", target_wcag_level)

    # --- 1. Pipeline Engine: Load & Process Data ---
    load_adapters()
    
    # Supabase: Load User Learning Dictionary
    user_learning_dict = {}
    if user_id:
        try:
            user_learning_dict = load_learning(user_id, supabase)
        except Exception as e:
            print(f"Failed to load user learning data: {e}")
            
    # Inject user learning dict into process_rows
    raw_rows = process_rows(load_reports(str(reports_dir)), user_learning_dict, user_id=user_id)
    
    print("DEBUG LOADED TARGET LEVEL:", target_wcag_level)
    print("DEBUG RAW AAA ROWS FOUND:", len([r for r in raw_rows if "enhanced" in str(r.get("ruleId", "")).lower() or "aaa" in str(r.get("ruleId", "")).lower()]))

    KNOWN_AAA_RULES = {
        "color-contrast-enhanced",
        "meta-refresh-no-exceptions",
        "no-autoplay-audio",
        "css-orientation-lock",
        "focus-appearance-enhanced",
        "identifies-input-purpose",
        "target-size-enhanced",
        "identical-links-same-purpose",
        "sia-r111",
        "focus-appearance"
    }
    
    KNOWN_AAA_CRITERIA = [
        "1.2.6", "1.2.7", "1.2.8", "1.2.9",
        "1.3.6", "1.4.6", "1.4.7", "1.4.8", "1.4.9",
        "2.1.3", "2.2.3", "2.2.4", "2.2.5", "2.2.6",
        "2.3.2", "2.3.3", "2.4.8", "2.4.9", "2.4.10",
        "2.5.5", "2.5.6", "3.1.3", "3.1.4", "3.1.5", "3.1.6",
        "3.2.5", "3.3.5", "3.3.6",
        "wcag146", "wcag148", "wcag248", "wcag249"
    ]
    
    rows = []
    for r in raw_rows:
        rule_id = str(r.get("ruleId") or "").lower()
        wcag_tag = str(r.get("wcag") or "").lower()
        
        hidden_tags = []
        for key in ["level", "issue_level", "wcag_level", "tags", "compliance"]:
            val = r.get(key)
            if isinstance(val, list):
                hidden_tags.extend([str(x).lower() for x in val])
            elif val:
                hidden_tags.append(str(val).lower())

        is_aaa = (
            r.get("wcag_level") == "AAA" or
            rule_id in KNOWN_AAA_RULES or
            any(crit in wcag_tag for crit in KNOWN_AAA_CRITERIA)
        )
        
        if target_wcag_level in ["A", "AA"] and is_aaa:
            continue
            
        if target_wcag_level == "A":
            is_aa = "aa" in wcag_tag or "aa" in rule_id or "aa" in hidden_tags
            if is_aa and not is_aaa:
                continue
        
        # Override to prevent downstream mapping downgrades
        if is_aaa:
            r["wcag_level"] = "AAA"
            
        rows.append(r)

    for r in rows:
        if not r.get("files"):
            page = r.get("page") or r.get("page_key")
            if page:
                r["files"] = [page]
    
    # --- 2. Separate Stat-Affecting Rows vs Export-Only Rows ---
    # Keep all rows (including nu-html-checker) for the Excel spreadsheet and raw payload
    export_rows = rows 
    
    # Filter out nu-html-checker from stats, clusters, and core metrics
    stat_rows = [r for r in rows if r.get("source") != "nu-html-checker"]

    # --- 3. Build Clusters & Calculate Metrics using ONLY stat_rows ---
    clusters = build_clusters(stat_rows, user_learning_dict)
    metrics = calculate_metrics(stat_rows, clusters)

    # --- 4. Construct Final Data Payload ---
    payload = {
        "violations": len(stat_rows),  # Total violation count ignores nu-html-checker
        "pages": metrics.get("pages_count", 0),
        "pages_list": metrics.get("pages", []),
        "clusters": clusters,
        "suggested_components": get_suggested_components(user_learning_dict),
        "emerging_patterns": get_emerging_patterns(user_learning_dict),
        "page_inventory_check": inspect_report_inventory(str(reports_dir)),
        # Use export_rows here so the full dataset is available in analysis.json if needed
        "rows": [ 
            { 
                "page": r.get("page") or r.get("page_key") or "Unknown",
                "component": r.get("component") or "Other",
                "issue_scope": r.get("issue_scope") or "Unknown",
                "source": r.get("source") or "-",
                "ruleId": r.get("ruleId") or r.get("wcag"),
                "message": r.get("message"),
                "pattern": r.get("pattern"),
                "selector": r.get("selector"),
                "dom": r.get("dom"), 
                "fingerprint": r.get("fingerprint"),
                "files": r.get("files") if isinstance(r.get("files"), list) else [r.get("page") or "Unknown"],
                "wcag": r.get("wcag") or r.get("ruleId"), 
            } for r in export_rows 
        ],
    }
    
    for key, value in metrics.items():
        if key not in payload:
            payload[key] = value

    job_id = _infer_job_id_from_reports_dir(reports_dir)
    payload["job_id"] = job_id

    # --- 5. Export JSON Data ---
    analysis_json = output_dir / "data" / "analysis.json"
    try:
        with analysis_json.open("w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
    except Exception as e:
        print(f"ERROR: Failed to write analysis JSON: {e}")

    # --- 6. Export Excel Workbook (Pass export_rows so the sheet is included) ---
    workbook_path = output_dir / "accessibility_analysis.xlsx"
    if 'export_xlsx' in globals() and export_xlsx: 
        export_xlsx(export_rows, clusters, metrics, workbook_path)

    # --- 7. Deploy Static Dashboard & Assets ---
    dashboard_template_dir = ROOT / "templates"
    static_templates_dir = ROOT / "static"
    
    _copy_tree(dashboard_template_dir, output_dir)
    _copy_tree(static_templates_dir, output_dir / "static")

    for html_file in dashboard_template_dir.glob("*.html"):
        shutil.copy2(html_file, output_dir / html_file.name)
    
    _copy_optional_tree(reports_dir / "virtual-screenreader", output_dir / "virtual-screenreader")
    _copy_optional_tree(reports_dir / "tab-map", output_dir / "tab-map")
    _copy_optional_tree(reports_dir / "contrast-checker", output_dir / "contrast")
    _copy_optional_tree(reports_dir / "dom-tree", output_dir / "dom-tree")
    _copy_optional_tree(reports_dir / "visual-preview", output_dir / "visual_review")
    _copy_optional_tree(reports_dir / "colorblind-checker", output_dir / "colorblind-checker")
    _copy_optional_tree(job_dir / "logs", output_dir / "logs")

    # --- 8. Supabase: Save Component Learning ---
    if user_id:
        save_learning(user_id, user_learning_dict, supabase)

    # --- 9. Final Status Return ---
    status = {
        "job_id": job_id,
        "job_dir": str(job_dir),
        "reports_dir": str(reports_dir),
        "output_dir": str(output_dir),
        "analysis_json": str(analysis_json),
        "workbook": str(workbook_path),
        "violations": payload["violations"],
        "pages": payload["pages"],
        "screenshots": {"job_id": job_id, "message": "Artifacts processed"}, 
    }
    
    status_path = output_dir / "analysis_status.json"
    status_path.write_text(json.dumps(status, indent=2), encoding="utf-8")
    
    return status