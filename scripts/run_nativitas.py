#!/usr/bin/env python3
"""NATIVITAS Phase 3A runner: live Prisma + portable/native readiness + regressions."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_tests(pattern: str) -> tuple[int, str, str, float]:
    env = dict(os.environ)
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


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)

    # Regressions first — protect FOUNDATIO/COMPOSITIO.
    subprocess.check_call([sys.executable, str(ROOT / "scripts/gen_manifests.py")], cwd=ROOT)
    code_f, out_f, err_f, sec_f = run_tests("test_foundatio*.py")
    code_c, out_c, err_c, sec_c = run_tests("test_compositio*.py")
    code_n, out_n, err_n, sec_n = run_tests("test_nativitas*.py")

    (reports / "nativitas-unittest-stdout.txt").write_text(
        out_f + "\n" + out_c + "\n" + out_n, encoding="utf-8"
    )
    (reports / "nativitas-unittest-stderr.txt").write_text(
        err_f + "\n" + err_c + "\n" + err_n, encoding="utf-8"
    )

    sys.path.insert(0, str(ROOT))
    from fabric.native_matrix import build_native_interface_matrix
    from fabric.prisma_adapter import probe_prisma_trees
    from fabric.prisma_live import PRISMA_COMMIT, resolve_fabric_prisma_bin

    matrix = build_native_interface_matrix()
    probe = probe_prisma_trees()
    try:
        bin_path = resolve_fabric_prisma_bin()
        bin_sha = sha256_file(bin_path)
    except Exception as exc:  # noqa: BLE001
        bin_path = None
        bin_sha = f"ERROR:{exc}"

    phase3a_pass = code_n == 0 and probe.get("sovereign_api") == "WIRED"
    summary = {
        "phase": "NATIVITAS",
        "version": "0.3.0-nativitas-3a",
        "base_compositio": "c328daa22fcdb011ff49bc70bd8a0e3f72acf3ef",
        "base_foundatio": "ce33395aa6446a263680b855e67aaf95dbf26dab",
        "prisma_commit": PRISMA_COMMIT,
        "foundatio_exit": code_f,
        "foundatio_seconds": round(sec_f, 3),
        "compositio_exit": code_c,
        "compositio_seconds": round(sec_c, 3),
        "nativitas_3a_exit": code_n,
        "nativitas_3a_seconds": round(sec_n, 3),
        "phase3a_pass": phase3a_pass and code_f == 0 and code_c == 0,
        "phase3b_native_el0": matrix["phase3b"],
        "resource_gate": matrix["resource_gate"],
        "prisma_probe": probe,
        "fabric_prisma_bin": str(bin_path) if bin_path else None,
        "fabric_prisma_sha256": bin_sha,
        "runtime_tier": "host-bridge",
        "native_el0": matrix["phase3b"],
        "production_clearance": False,
        "live_market": 0,
        "nativitas_complete": False,
        "note": "Phase 3B BLOCKED until disk/QEMU/soak clear; host must not fake Native PASS",
    }
    (reports / "nativitas-summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    (reports / "native-interface-matrix.json").write_text(
        json.dumps(matrix, indent=2) + "\n", encoding="utf-8"
    )

    sys.stdout.write(out_f + out_c + out_n)
    sys.stderr.write(err_f + err_c + err_n)
    print(json.dumps({"phase3a_pass": summary["phase3a_pass"], "phase3b": summary["phase3b_native_el0"]}, indent=2))
    return 0 if summary["phase3a_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
