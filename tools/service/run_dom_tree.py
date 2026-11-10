from __future__ import annotations

from pathlib import Path
import sys

from tools.service.tool_run_dom_tree import run_dom_tree


def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: python -m service.run_dom_tree <job_dir>")
        raise SystemExit(1)

    job_dir = Path(sys.argv[1])
    run_dom_tree(job_dir)
    print("dom tree reports written under:", job_dir / "reports" / "dom-tree")


if __name__ == "__main__":
    main()