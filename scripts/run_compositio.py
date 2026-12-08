#!/usr/bin/env python3
"""Run FOUNDATIO regression + COMPOSITIO suite; write summary."""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_tests(pattern: str) -> tuple[int, str, str, float]:
    env = dict(**{k: v for k, v in __import__("os").environ.items()})
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    t0 = time.perf_counter()
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "unittest",
            "discover",
            "-s",
            "tests",
            "-p",
            pattern,
            "-v",
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    return proc.returncode, proc.stdout, proc.stderr, time.perf_counter() - t0


def main() -> int:
    subprocess.check_call([sys.executable, str(ROOT / "scripts/gen_manifests.py")], cwd=ROOT)
    code1, out1, err1, sec1 = run_tests("test_foundatio*.py")
    code2, out2, err2, sec2 = run_tests("test_compositio*.py")
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "compositio-unittest-stdout.txt").write_text(
        out1 + "\n" + out2, encoding="utf-8"
    )
    (ROOT / "reports" / "compositio-unittest-stderr.txt").write_text(
        err1 + "\n" + err2, encoding="utf-8"
    )
    summary = {
        "foundatio_regression_exit": code1,
        "foundatio_seconds": round(sec1, 3),
        "compositio_exit": code2,
        "compositio_seconds": round(sec2, 3),
        "pass": code1 == 0 and code2 == 0,
        "runtime_tier": "host-bridge",
        "native_el0": "BLOCKED",
        "production_clearance": False,
        "live_market": 0,
        "version": "COMPOSITIO 0.2.0",
        "base_commit_foundatio": "ce33395aa6446a263680b855e67aaf95dbf26dab",
    }
    (ROOT / "reports" / "compositio-summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    sys.stdout.write(out1 + out2)
    sys.stderr.write(err1 + err2)
    return 0 if summary["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
