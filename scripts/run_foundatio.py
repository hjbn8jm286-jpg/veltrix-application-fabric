#!/usr/bin/env python3
"""Run FOUNDATIO unit/E2E suite and write summary report."""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    env = dict(**{k: v for k, v in __import__("os").environ.items()})
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    subprocess.check_call([sys.executable, str(ROOT / "scripts/gen_manifests.py")], cwd=ROOT)
    t0 = time.perf_counter()
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    elapsed = time.perf_counter() - t0
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "unittest-stdout.txt").write_text(proc.stdout, encoding="utf-8")
    (ROOT / "reports" / "unittest-stderr.txt").write_text(proc.stderr, encoding="utf-8")
    summary = {
        "exit_code": proc.returncode,
        "elapsed_s": round(elapsed, 3),
        "runtime_tier": "host-bridge",
        "native_el0": "BLOCKED",
        "production_clearance": False,
        "live_market": 0,
        "pass": proc.returncode == 0,
    }
    (ROOT / "reports" / "foundatio-summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    sys.stdout.write(proc.stdout)
    sys.stderr.write(proc.stderr)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
