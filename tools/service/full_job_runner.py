"""
Full Job Runner

The master orchestration script for the tooling pipeline. It evaluates the job 
configuration to determine if authentication is required, selects the appropriate 
tool modules (authenticated vs. public), and spawns subprocesses to execute 
each requested accessibility scanner.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
import concurrent.futures
import os

from tools.service.prepare_public_job import prepare_public_job

DEFAULT_TOOLS = [
    "axe-core",
    "html-sniffer",
    "oobee",
    "lighthouse",
    "ibm",
    "uuv",
    "alfa",
    "speca11y",
    "a11yhawk",
    "pa11y-axe",
    "pa11y-htmlcs",
    "nu-html-checker",
]

AUTH_TOOL_MODULES = {
    "axe-core": "service.run_authenticated_axe_core",
    "html-sniffer": "service.run_authenticated_html_sniffer",
    "oobee": "service.run_authenticated_oobee",
    "lighthouse": "service.run_authenticated_lighthouse",
    "ibm": "service.run_authenticated_ibm",
    "uuv": "service.run_authenticated_uuv",
    "alfa": "service.run_authenticated_alfa",
    "speca11y": "service.run_authenticated_speca11y",
    "nu-html-checker": "service.run_authenticated_nu_html_checker",
    "a11yhawk": "service.run_authenticated_a11yhawk",
    "pa11y-htmlcs": "service.run_authenticated_pa11y_htmlcs",
    "pa11y-axe": "service.run_authenticated_pa11y_axe",
    "virtual-screenreader": "service.run_virtual_screenreader",
    "tab-map": "service.run_tab_map",
    "contrast-checker": "service.run_contrast_checker",
    "dom-tree": "service.run_dom_tree",
    "colorblind-checker": "service.run_colorblind_checker",
}

PUBLIC_TOOL_MODULES = {
    "axe-core": "service.run_axe_core",
    "html-sniffer": "service.run_html_sniffer",
    "oobee": "service.run_oobee",
    "lighthouse": "service.run_lighthouse",
    "ibm": "service.run_ibm",
    "uuv": "service.run_uuv",
    "alfa": "service.run_alfa",
    "pa11y-axe": "service.run_pa11y_axe",
    "nu-html-checker": "service.run_nu_html_checker",
    "pa11y-htmlcs": "service.run_pa11y_htmlcs",
    "virtual-screenreader": "service.run_virtual_screenreader",
    "tab-map": "service.run_tab_map",
    "contrast-checker": "service.run_contrast_checker",
    "dom-tree": "service.run_dom_tree",
    "colorblind-checker": "service.run_colorblind_checker",
    "speca11y": "service.run_speca11y",
    "a11yhawk": "service.run_a11yhawk",
}

def _run_command(cmd: list[str], *, cwd: Path | None = None, timeout: int | None = None, env: dict | None = None) -> subprocess.CompletedProcess:
    """Helper to safely execute external shell commands with an optional timeout."""
    return subprocess.run(
        cmd, 
        cwd=str(cwd) if cwd else None, 
        check=False, 
        timeout=timeout, 
        env=env,
        capture_output=True, # <-- Prevents Node from spamming the container's stdout
        text=True            # <-- Keeps the output as readable strings in memory if you need to debug later
    )


def _load_status(path: Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))

def _execute_single_tool(tool: str, module: str, job_id: str, auth_service_dir: Path, reports_dir: Path, env: dict | None = None) -> dict:
    """
    Worker function to execute a single accessibility tool in an isolated subprocess.
    Designed to be run concurrently with a strict timeout.
    """
    tool_reports_dir = reports_dir / tool
    skip_marker = tool_reports_dir / "SKIPPED"
    
    print(f"🔄 Launching {tool}...")
    
    try:
        result = _run_command(
            [sys.executable, "-m", module, f"jobs/{job_id}"],
            cwd=auth_service_dir,
            timeout=300,
            env=env
        )
    except subprocess.TimeoutExpired:
        print(f"⏱️ ❌ {tool} timed out after 5 minutes and was forcefully terminated!")
        return {
            "status": "error",
            "returncode": -1,
            "report_count": 0,
            "reports_dir": str(tool_reports_dir),
            "message": "Tool execution timed out and was killed by the orchestrator."
        }

    if skip_marker.exists():
        print(f"⏭️  {tool} skipped (via SKIPPED marker)")
        return {
            "status": "skipped",
            "message": skip_marker.read_text(encoding="utf-8").strip(),
            "reports_dir": str(tool_reports_dir),
        }

    report_count = len(list(tool_reports_dir.glob("*.json"))) if tool_reports_dir.exists() else 0

    if result.returncode == 0:
        print(f"✅ {tool} completed successfully ({report_count} reports)")
        return {
            "status": "ok",
            "report_count": report_count,
            "reports_dir": str(tool_reports_dir),
        }
    elif report_count > 0:
        print(f"⚠️  {tool} finished with warnings ({report_count} reports generated)")
        return {
            "status": "partial",
            "returncode": result.returncode,
            "report_count": report_count,
            "reports_dir": str(tool_reports_dir),
            "message": "Tool returned non-zero but produced report files",
        }
    else:
        print(f"❌ {tool} failed (Code: {result.returncode})")
        return {
            "status": "error",
            "returncode": result.returncode,
            "report_count": 0,
            "reports_dir": str(tool_reports_dir),
        }

def run_full_job(
    *,
    job_id: str,
    job_config: Path,
    auth_service_dir: Path,
    analysis_repo_dir: Path,
    tools: list[str] | None = None,
    skip_analysis: bool = False,
) -> dict:
    """
    Executes the complete analysis lifecycle:
    1. Triggers authentication (if required).
    2. Runs all requested scraping/scanning tools in parallel.
    3. Triggers the final analysis/dashboard generation.
    """
    tools = list(tools or DEFAULT_TOOLS)

    # Automatically expand grouped tools into their specific runner variants
    TOOL_EXPANSIONS = {
        "pa11y": ["pa11y-axe", "pa11y-htmlcs"],
        "visual-explorer": [
            "virtual-screenreader",
            "tab-map",
            "contrast-checker",
            "colorblind-checker",
            "dom-tree"
        ],
    }

    expanded_tools = []
    for tool in tools:
        expanded_tools.extend(TOOL_EXPANSIONS.get(tool, [tool]))

    # Deduplicate while preserving order
    tools = list(dict.fromkeys(expanded_tools))

    auth_service_dir = auth_service_dir.resolve()
    analysis_repo_dir = analysis_repo_dir.resolve()
    job_config = job_config.resolve()

    job_dir = auth_service_dir / "jobs" / job_id
    reports_dir = job_dir / "reports"
    analysis_dir = job_dir / "analysis"

    config_data = json.loads(job_config.read_text(encoding="utf-8"))
    credentials = config_data.get("credentials") or {}
    login_entry_url = str(config_data.get("login_entry_url") or "").strip()
    username = str(credentials.get("username") or "").strip()
    password = str(credentials.get("password") or "").strip()
    job_type = str(config_data.get("job_type") or "code").strip().lower()

    # If it's a visual review, strip out all heavy code engines from the tools list
    if job_type == "visual":
        print(f"👁️ Visual Review Mode: Stripping out automated code engines for {job_id}")
        visual_tools = [
            "virtual-screenreader", "tab-map", "contrast-checker", 
            "colorblind-checker", "dom-tree"
        ]
        tools = [t for t in tools if t in visual_tools]
        if not tools:
            # If no specific tools were passed, run them all by default
            tools = visual_tools
            
        # We can also safely skip the ETL analysis builder for visual reviews
        skip_analysis = True

    # Capture device type and inject it into a new environment dict
    device_type = str(config_data.get("device_type") or "desktop").strip().lower()
    job_env = os.environ.copy()
    job_env["DEVICE_TYPE"] = device_type

    requires_auth = bool(login_entry_url or username or password)
    tool_modules = AUTH_TOOL_MODULES if requires_auth else PUBLIC_TOOL_MODULES

    summary = {
        "job_id": job_id,
        "job_dir": str(job_dir),
        "job_config": str(job_config),
        "reports_dir": str(reports_dir),
        "analysis_dir": str(analysis_dir),
        "auth": {"status": "pending"},
        "tools": {},
        "analysis": {"status": "skipped" if skip_analysis else "pending"},
    }

    status_path = job_dir / "status.json"

    # --- 1. AUTHENTICATION PHASE ---
    if requires_auth:
        print(f"\n🔐 Executing Authentication for Job {job_id}...")
        prepare_cmd = [
            sys.executable,
            "run_job.py",
            f"jobs/{job_id}",
            str(job_config),
        ]
        # Pass the environment so the login script loads the mobile layout if needed
        prepare_result = _run_command(prepare_cmd, cwd=auth_service_dir, env=job_env)

        job_status = _load_status(status_path)

        if prepare_result.returncode != 0:
            print("❌ Authentication script failed.")
            summary["auth"] = {
                "status": "error",
                "returncode": prepare_result.returncode,
                "message": "run_job.py failed",
            }
            _write_summary(job_dir, summary)
            return summary

        if not job_status.get("auth_success"):
            print("❌ Authentication failed (Invalid Credentials/Timeout).")
            summary["auth"] = {
                "status": "error",
                "message": job_status.get("message", "Authentication failed"),
            }
            _write_summary(job_dir, summary)
            return summary

        print("✅ Authentication successful.")
        summary["auth"] = {
            "status": "ok",
            "message": job_status.get("message", "Authentication succeeded"),
            "final_url": job_status.get("final_url"),
        }
    else:
        print(f"\n🌐 Executing Public Job {job_id} (No Auth required)")
        job_status = prepare_public_job(job_dir, job_config)
        summary["auth"] = {
            "status": "skipped",
            "message": job_status.get("message", "Authentication not required"),
        }

    # --- 2. TOOL EXECUTION PHASE (PARALLEL) ---
    print(f"\n⚡ Spawning {len(tools)} analysis tools concurrently...")
    
    max_workers = 2

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_tool = {}
        for tool in tools:
            module = tool_modules.get(tool)
            if not module:
                summary["tools"][tool] = {
                    "status": "error",
                    "message": f"Unknown tool: {tool}",
                }
                continue
            
            future = executor.submit(
                _execute_single_tool, 
                tool, 
                module, 
                job_id, 
                auth_service_dir, 
                reports_dir,
                job_env
            )
            future_to_tool[future] = tool

        for future in concurrent.futures.as_completed(future_to_tool):
            tool = future_to_tool[future]
            try:
                tool_summary = future.result()
                summary["tools"][tool] = tool_summary
            except Exception as exc:
                print(f"❌ {tool} generated an unhandled exception: {exc}")
                summary["tools"][tool] = {
                    "status": "error",
                    "message": str(exc)
                }

    # --- 3. ANALYSIS PHASE ---
    if not skip_analysis:
        print("\n📈 Building Systemic Dashboard and Analytics...")
        analysis_cmd = [
            sys.executable,
            "-m", "analyzer.run_job_analysis",
            "--reports-dir",
            str(reports_dir),
            "--output-dir",
            str(analysis_dir),
        ]
        analysis_result = _run_command(analysis_cmd, cwd=analysis_repo_dir)

        if analysis_result.returncode == 0:
            print("✅ Dashboard built successfully!")
            summary["analysis"] = {
                "status": "ok",
                "output_dir": str(analysis_dir),
                "dashboard": str(analysis_dir / "dashboard.html"),
                "workbook": str(analysis_dir / "accessibility_analysis.xlsx"),
            }
        else:
            print("❌ Dashboard generation failed.")
            summary["analysis"] = {
                "status": "error",
                "returncode": analysis_result.returncode,
                "output_dir": str(analysis_dir),
            }
    else:
        print("\n👁️ Visual Mode: Skipping ETL, copying static frontend assets only...")
        import shutil
        import re
        
        analysis_dir.mkdir(parents=True, exist_ok=True)
        
        # 1. Agnostic recursive search for static assets and HTML templates
        static_dest = analysis_dir / "static"
        
        candidate_static = []
        candidate_htmls = []
        
        # Scan from the root app dir
        for root, dirs, files in os.walk(str(auth_service_dir.parent) if auth_service_dir.parent.exists() else str(auth_service_dir)):
            if any(skip in root for skip in ["node_modules", ".git", "venv", "jobs"]):
                continue
                
            if "static" in dirs:
                static_path = Path(root) / "static"
                if (static_path / "css").exists() or (static_path / "js").exists():
                    candidate_static.append(static_path)
                    
            for file in files:
                if file.endswith(".html"):
                    candidate_htmls.append(Path(root) / file)
                    
        if candidate_static:
            shutil.copytree(candidate_static[0], static_dest, dirs_exist_ok=True)
            print(f"✅ Copied static assets from {candidate_static[0]}")
        else:
            print("⚠️ WARNING: Could not locate static folder.")
            
        required_htmls = ["dashboard.html", "virtual_screenreader.html", "visual-explorer.html", "colorblind_report.html", "tab_map.html", "dom_tree.html", "index.html"]
        for html_path in candidate_htmls:
            if html_path.name in required_htmls:
                dest = analysis_dir / html_path.name
                if not dest.exists():
                    shutil.copy2(html_path, dest)
                    print(f"✅ Copied template {html_path.name}")
                    
        # 2. Generate a minimal data/analysis.json so the frontend JS doesn't crash on load
        data_dir = analysis_dir / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        
        def clean_name(url):
            u = re.sub(r"^https?://", "", str(url).strip())
            return re.sub(r"[^\w\-]", "_", u).strip("_")
            
        target_urls = config_data.get("target_urls", [])
        mock_analysis = {
            "summary": {"violations": 0},
            "pages": [{"page": clean_name(u), "url": u, "page_display": u} for u in target_urls]
        }
        
        (data_dir / "analysis.json").write_text(json.dumps(mock_analysis, indent=2), encoding="utf-8")
        print("✅ Generated mock data/analysis.json")
        
        # 3. Simulate ETL Engine: Copy tool reports into the analysis directory so frontend fetches work natively
        if reports_dir.exists():
            for tool_folder in reports_dir.iterdir():
                if tool_folder.is_dir():
                    # Check if it's a visual tool (they don't generate massive json violation arrays, just manifests/images)
                    if tool_folder.name in ["virtual-screenreader", "tab-map", "contrast-checker", "colorblind-checker", "dom-tree", "visual-preview"]:
                        dest_folder = analysis_dir / tool_folder.name
                        shutil.copytree(tool_folder, dest_folder, dirs_exist_ok=True)
                        print(f"✅ Migrated {tool_folder.name} assets into analysis directory")
        
        # 4. Determine the correct entry point
        entry_point = "dashboard.html"
        for name in ["virtual_screenreader.html", "virtual-screenreader.html", "visual-explorer.html"]:
            if (analysis_dir / name).exists():
                entry_point = name
                break
                
        summary["analysis"] = {
            "status": "skipped",
            "output_dir": str(analysis_dir),
            "dashboard": str(analysis_dir / entry_point),
        }

    _write_summary(job_dir, summary)
    return summary


def _write_summary(job_dir: Path, summary: dict) -> None:
    job_dir.mkdir(parents=True, exist_ok=True)
    summary_path = job_dir / "full_job_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")