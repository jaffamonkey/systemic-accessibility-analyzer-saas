from __future__ import annotations
import subprocess
from pathlib import Path

def run_colorblind_checker(job_dir: Path) -> None:
    absolute_job_dir = job_dir.resolve()
    runner_dir = Path(__file__).resolve().parents[1] / "tool_runners" / "colorblind-checker"
    script_path = runner_dir / "run_colorblind.js"

    subprocess.run(
        ["node", str(script_path), str(absolute_job_dir)], 
        cwd=str(runner_dir),
        check=True,
    )