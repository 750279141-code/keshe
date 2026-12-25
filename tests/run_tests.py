"""Run all acceptance tests and keep UTF-8 evidence in results/.

Usage:  python tests/run_tests.py
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
TESTS = [
    ("test_protocol", ROOT / "tests" / "test_protocol.py"),
    ("test_sim_discovery", ROOT / "tests" / "test_sim_discovery.py"),
]


def main() -> int:
    RESULTS.mkdir(exist_ok=True)
    failed = False
    lines: list[str] = []
    for name, path in TESTS:
        proc = subprocess.run(
            [sys.executable, str(path)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=180,
        )
        output = (proc.stdout or "") + (proc.stderr or "")
        (RESULTS / f"{name}_output.txt").write_text(output, encoding="utf-8")
        lines.append(output.strip())
        print(output.strip())
        if proc.returncode != 0:
            failed = True
    (RESULTS / "test_summary.txt").write_text(
        "\n".join(lines) + f"\n\nreturncode={'failed' if failed else '0'}\n",
        encoding="utf-8",
    )
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
