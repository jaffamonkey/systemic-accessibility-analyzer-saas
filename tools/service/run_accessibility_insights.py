from __future__ import annotations

from pathlib import Path
import sys

from tools.service.tool_run_accessibility_insights import run_accessibility_insights


def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: python -m service.run_accessibility_insights <job_dir>")
        raise SystemExit(1)

    job_dir = Path(sys.argv[1])
    run_accessibility_insights(job_dir, require_storage_state=False)
    print("Accessibility Insights reports written under:", job_dir / "reports" / "accessibility-insights")


if __name__ == "__main__":
    main()