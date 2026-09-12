from __future__ import annotations

from pathlib import Path

from tools.service.tool_runner_common import run_node_tool


def tool_run_accessibility_insights(job_dir: Path, *, require_storage_state: bool = True) -> None:
    run_node_tool(
        job_dir,
        "accessibility-insights",
        "run_accessibility_insights.js",
        log_name="accessibility-insights.log",
        require_storage_state=require_storage_state,
    )
