#!/usr/bin/env python3
"""Explicit E2E Suite Self-Verification Harness (Positive + M00 Empty Control + M01-M29 Mutants).

ONLY module permitted to import `helpers/synthetic_fixture.py`!
Executes real subprocess invocations of `/home/antigravity/tests/e2e/run_e2e.py`
against isolated `chmod 700` temporary target roots, verifying:
  1. Positive Fixture run (`--tier all`): 100% PASS with exact tier floor assertions
     (Tier 1 >= 125, Tier 2 >= 125, Tier 3 >= 25, Tier 4 >= 13, Total >= 288).
  2. M00 Empty-Directory Control run across all 4 tiers: EVERY tier FAILS loudly
     (proving ZERO silent synthetic fallback).
  3. 29 Surgical Single-Defect Negative Mutants (M01-M29): EVERY mutant exits
     non-zero AND the failing test ID in `--json-report` matches `expected_test_regex`.
  4. Unconditional cleanup of every temporary directory in `finally:`.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

E2E_DIR = Path(__file__).resolve().parent
if str(E2E_DIR) not in sys.path:
    sys.path.insert(0, str(E2E_DIR))

from helpers.synthetic_fixture import (  # noqa: E402
    MUTANT_BATTERY,
    MutantSpec,
    apply_mutant,
    build_positive_fixture,
)

PYTHON_BIN = "/opt/pyenv/shims/python3"
RUN_E2E = E2E_DIR / "run_e2e.py"


def _mkdtemp_700(prefix: str) -> Path:
    d = Path(tempfile.mkdtemp(prefix=prefix))
    os.chmod(d, 0o700)
    return d


def _invoke_runner(
    target_root: Path,
    report_path: Path,
    *,
    tier: str = "all",
    failfast: bool = False,
    pattern: str | None = None,
) -> tuple[int, str, str, dict[str, Any]]:
    cmd = [
        PYTHON_BIN,
        str(RUN_E2E),
        "--tier",
        tier,
        "--target-root",
        str(target_root),
        "--json-report",
        str(report_path),
    ]
    if failfast:
        cmd.append("--failfast")
    if pattern:
        cmd.extend(["-k", pattern])
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180, check=False)
    report: dict[str, Any] = {}
    if report_path.exists():
        report = json.loads(report_path.read_text(encoding="utf-8"))
    return proc.returncode, proc.stdout, proc.stderr, report


def _run_positive_check() -> tuple[bool, dict[str, Any], float]:
    tmp = _mkdtemp_700("dialectica_e2e_pos_")
    t0 = time.monotonic()
    try:
        build_positive_fixture(tmp)
        report_path = tmp / "pos_report.json"
        rc, stdout, stderr, report = _invoke_runner(tmp, report_path, tier="all", failfast=False)
        elapsed = time.monotonic() - t0
        print(stdout)
        if stderr.strip():
            print(stderr, file=sys.stderr)

        if rc != 0:
            print(f"[FAIL] Positive fixture exited {rc} (expected 0)", file=sys.stderr)
            return False, report, elapsed

        tiers_by_num = {t["tier"]: t for t in report.get("tiers", [])}
        floors = {"1": 125, "2": 125, "3": 25, "4": 13}
        for tnum, floor in floors.items():
            ran = tiers_by_num.get(tnum, {}).get("ran", 0)
            passed = tiers_by_num.get(tnum, {}).get("pass", 0)
            if ran < floor or passed != ran:
                print(
                    f"[FAIL] Tier {tnum} floor/pass violation: ran={ran}, pass={passed}, floor={floor}",
                    file=sys.stderr,
                )
                return False, report, elapsed

        totals = report.get("totals", {})
        if totals.get("ran", 0) < 288 or totals.get("fail", 1) != 0 or totals.get("err", 1) != 0 or totals.get("skip", 1) != 0:
            print(f"[FAIL] Totals check failed: {totals}", file=sys.stderr)
            return False, report, elapsed

        print(
            f"[PASS] Positive Fixture: {totals['pass']}/{totals['ran']} PASSED in {elapsed:.2f}s "
            f"(T1={tiers_by_num['1']['ran']}, T2={tiers_by_num['2']['ran']}, "
            f"T3={tiers_by_num['3']['ran']}, T4={tiers_by_num['4']['ran']})"
        )
        return True, report, elapsed
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _run_m00_empty_control() -> tuple[bool, float]:
    tmp = _mkdtemp_700("dialectica_e2e_m00_")
    t0 = time.monotonic()
    try:
        # Check every single tier independently fails loudly on an empty directory
        for tier in ("1", "2", "3", "4"):
            report_path = tmp / f"m00_t{tier}.json"
            rc, _, _, report = _invoke_runner(tmp, report_path, tier=tier, failfast=True)
            totals = report.get("totals", {})
            if rc == 0 or (totals.get("fail", 0) + totals.get("err", 0)) == 0:
                print(
                    f"[FAIL] M00 Empty-Directory Control: Tier {tier} did NOT fail loudly (rc={rc}, totals={totals})",
                    file=sys.stderr,
                )
                return False, time.monotonic() - t0
        elapsed = time.monotonic() - t0
        print(f"[PASS] M00 Empty-Directory Control: ALL 4 tiers failed loudly ({elapsed:.2f}s)")
        return True, elapsed
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _run_single_mutant(spec: MutantSpec) -> tuple[bool, str, float]:
    tmp = _mkdtemp_700(f"dialectica_e2e_{spec.mutant_id.lower()}_")
    t0 = time.monotonic()
    try:
        build_positive_fixture(tmp)
        apply_mutant(tmp, spec)
        report_path = tmp / f"{spec.mutant_id}.json"

        rc, stdout, stderr, report = _invoke_runner(
            tmp,
            report_path,
            tier=spec.target_tier,
            failfast=False,
            pattern=spec.target_pattern,
        )
        elapsed = time.monotonic() - t0
        failures = report.get("failures", [])
        failing_ids = [f["test_id"] for f in failures]

        if rc == 0 or not failing_ids:
            msg = f"ESCAPED (rc={rc}, failures=0)"
            return False, msg, elapsed

        matched = [tid for tid in failing_ids if re.search(spec.expected_test_regex, tid)]
        if not matched:
            msg = (
                f"WRONG_CATCH: failing_ids={failing_ids} did not match "
                f"expected_regex={spec.expected_test_regex!r}"
            )
            return False, msg, elapsed

        return True, f"CAUGHT by {matched[0]}", elapsed
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    t_total = time.monotonic()
    print("=" * 84, flush=True)
    print("Dialectica E2E Self-Verification Harness (Positive + M00 Empty + 29 Mutants)", flush=True)
    print("=" * 84, flush=True)

    ok_pos, _, pos_time = _run_positive_check()
    sys.stdout.flush()
    if not ok_pos:
        print("ABORTING: Positive fixture check failed.", file=sys.stderr, flush=True)
        return 1

    ok_m00, m00_time = _run_m00_empty_control()
    sys.stdout.flush()

    mutant_results: list[tuple[str, bool, str, float]] = []
    for spec in MUTANT_BATTERY:
        ok, detail, dt = _run_single_mutant(spec)
        mutant_results.append((spec.mutant_id, ok, detail, dt))
        status_tag = "PASS" if ok else "FAIL"
        print(
            f"[{status_tag}] {spec.mutant_id} ({spec.features:<7} | T{spec.target_tier}) "
            f"{spec.description:<52} -> {detail} ({dt:.2f}s)",
            flush=True,
        )

    caught_count = sum(1 for _, ok, _, _ in mutant_results if ok)
    total_mutants = len(mutant_results)
    all_ok = ok_pos and ok_m00 and (caught_count == total_mutants)
    total_elapsed = time.monotonic() - t_total

    print("=" * 84, flush=True)
    print(f"Positive Fixture : {'PASS' if ok_pos else 'FAIL'} ({pos_time:.2f}s)", flush=True)
    print(f"M00 Empty Control: {'PASS' if ok_m00 else 'FAIL'} ({m00_time:.2f}s)", flush=True)
    print(f"Mutants Caught   : {caught_count}/{total_mutants}", flush=True)
    print(f"Total Elapsed    : {total_elapsed:.2f}s", flush=True)
    print(f"HARNESS VERDICT  : {'ALL CHECKS PASSED (exit 0)' if all_ok else 'FAILED (exit 1)'}", flush=True)
    print("=" * 84, flush=True)
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
