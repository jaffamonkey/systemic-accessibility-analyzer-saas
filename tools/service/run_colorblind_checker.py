from __future__ import annotations
from pathlib import Path
import sys
from tools.service.tool_run_colorblind_checker import run_colorblind_checker

def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: python -m service.run_colorblind_checker <job_dir>")
        raise SystemExit(1)

    job_dir = Path(sys.argv[1])
    run_colorblind_checker(job_dir)
    print("colorblind-checker reports written under:", job_dir / "reports" / "colorblind-checker")

if __name__ == "__main__":
    main()