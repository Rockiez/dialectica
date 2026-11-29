#!/usr/bin/env python3
"""Dialectica E2E Test Suite Runner CLI (Tiers 1-4 Opaque-Box + Tier 5 Adversarial).

Usage:
    /opt/pyenv/shims/python3 /home/antigravity/tests/e2e/run_e2e.py [OPTIONS]

Options:
    --tier {1,2,3,4,5,all,1-5}  Select one tier, Tiers 1-4 (all, default), Tier 5, or Tiers 1-5
    -v, --verbose               Verbose unittest output (verbosity=2)
    --failfast                  Abort on first failure or error
    -k, --pattern PATTERN       Optional substring filter on full test IDs
    --target-root PATH          Override DIALECTICA_TARGET_ROOT (default: env or /home/antigravity)
    --json-report PATH          Write structured JSON summary & failure details
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import unittest
from pathlib import Path
from typing import Any

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/opt/ms-playwright")

E2E_DIR = Path(__file__).resolve().parent
if str(E2E_DIR) not in sys.path:
    sys.path.insert(0, str(E2E_DIR))

TIERS: list[tuple[str, str, str]] = [
    ("1", "Tier 1 (Features)", "tier1_features"),
    ("2", "Tier 2 (Boundaries)", "tier2_boundaries"),
    ("3", "Tier 3 (Pairwise)", "tier3_pairwise"),
    ("4", "Tier 4 (Scenarios)", "tier4_scenarios"),
]

TIER5: tuple[str, str, str] = ("5", "Tier 5 (Adversarial)", "tier5_adversarial")


def _restore_blocking_stdio() -> None:
    """Restore blocking mode on stdout/stderr (guards against Playwright/Node O_NONBLOCK)."""
    for fd in (1, 2):
        try:
            os.set_blocking(fd, True)
        except OSError:
            pass


def _iter_tests(suite: unittest.TestSuite) -> list[unittest.TestCase]:
    out: list[unittest.TestCase] = []
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            out.extend(_iter_tests(item))
        else:
            out.append(item)
    return out


def _build_filtered_suite(tier_dir: Path, pattern: str | None) -> unittest.TestSuite:
    loader = unittest.TestLoader()
    discovered = loader.discover(
        start_dir=str(tier_dir),
        pattern="test_*.py",
        top_level_dir=str(E2E_DIR),
    )
    cases = _iter_tests(discovered)
    cases.sort(key=lambda c: c.id())
    if pattern:
        needle = pattern.lower()
        cases = [c for c in cases if needle in c.id().lower()]
    suite = unittest.TestSuite()
    for c in cases:
        suite.addTest(c)
    return suite


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run Dialectica E2E Test Suite (Tiers 1-4 Opaque-Box + Tier 5 Adversarial)"
    )
    parser.add_argument(
        "--tier",
        choices=("1", "2", "3", "4", "5", "all", "1-5"),
        default="all",
        help="Tier to execute: 1..4, 5 (Adversarial), all (Tiers 1-4 default), or 1-5 (all 5 tiers)",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable verbose per-test output",
    )
    parser.add_argument(
        "--failfast",
        action="store_true",
        help="Stop on first test failure or error",
    )
    parser.add_argument(
        "-k",
        "--pattern",
        default=None,
        help="Substring filter matching full test IDs",
    )
    parser.add_argument(
        "--target-root",
        default=None,
        help="Workspace target root (overrides DIALECTICA_TARGET_ROOT)",
    )
    parser.add_argument(
        "--json-report",
        default=None,
        help="Path to write JSON execution report",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    if args.target_root:
        os.environ["DIALECTICA_TARGET_ROOT"] = str(Path(args.target_root).resolve())
    elif not os.environ.get("DIALECTICA_TARGET_ROOT", "").strip():
        os.environ["DIALECTICA_TARGET_ROOT"] = "/home/antigravity"

    resolved_root = os.environ["DIALECTICA_TARGET_ROOT"]
    if args.tier == "all":
        selected = list(TIERS)
    elif args.tier == "1-5":
        selected = list(TIERS) + [TIER5]
    elif args.tier == "5":
        selected = [TIER5]
    else:
        selected = [t for t in TIERS if t[0] == args.tier]

    tier_reports: list[dict[str, Any]] = []
    all_failures: list[dict[str, str]] = []

    total_ran = 0
    total_pass = 0
    total_fail = 0
    total_err = 0
    total_skip = 0
    total_unexpected_success = 0
    t_all_start = time.monotonic()

    print(f"DIALECTICA_TARGET_ROOT={resolved_root}")
    print(f"PLAYWRIGHT_BROWSERS_PATH={os.environ.get('PLAYWRIGHT_BROWSERS_PATH', '')}")

    try:
        for tier_num, tier_label, subdir in selected:
            tier_dir = E2E_DIR / subdir
            suite = _build_filtered_suite(tier_dir, args.pattern)
            t0 = time.monotonic()
            runner = unittest.TextTestRunner(
                verbosity=2 if args.verbose else 1,
                failfast=args.failfast,
            )
            _restore_blocking_stdio()
            result = runner.run(suite)
            _restore_blocking_stdio()
            elapsed = time.monotonic() - t0

            ran = result.testsRun
            fails = len(result.failures)
            errs = len(result.errors)
            skips = len(result.skipped)
            unexp = len(result.unexpectedSuccesses)
            passed = max(0, ran - fails - errs - skips - unexp)

            total_ran += ran
            total_pass += passed
            total_fail += fails
            total_err += errs
            total_skip += skips
            total_unexpected_success += unexp

            tier_reports.append(
                {
                    "tier": tier_num,
                    "label": tier_label,
                    "ran": ran,
                    "pass": passed,
                    "fail": fails,
                    "err": errs,
                    "skip": skips,
                    "unexpected_success": unexp,
                    "time_s": round(elapsed, 3),
                }
            )

            for tc, tb in result.failures:
                all_failures.append({"tier": tier_num, "test_id": tc.id(), "status": "FAIL", "message": tb})
            for tc, tb in result.errors:
                all_failures.append({"tier": tier_num, "test_id": tc.id(), "status": "ERROR", "message": tb})
            for tc, reason in result.skipped:
                all_failures.append({"tier": tier_num, "test_id": tc.id(), "status": "SKIP", "message": str(reason)})
            for tc in result.unexpectedSuccesses:
                all_failures.append({"tier": tier_num, "test_id": tc.id(), "status": "UNEXPECTED_SUCCESS", "message": ""})

            if args.failfast and (fails or errs):
                break
    finally:
        # Unconditionally tear down shared Playwright browser processes
        try:
            from helpers.browser_harness import BrowserPool

            BrowserPool.close_all()
        except Exception:
            pass

    total_time = time.monotonic() - t_all_start
    passed_all = (
        total_ran > 0
        and total_fail == 0
        and total_err == 0
        and total_skip == 0
        and total_unexpected_success == 0
    )

    _restore_blocking_stdio()
    print("\n" + "=" * 78)
    print(f"{'Tier':<24} | {'Ran':>4} | {'Pass':>4} | {'Fail':>4} | {'Err':>4} | {'Skip':>4} | {'Time (s)':>8}")
    print("-" * 78)
    for tr in tier_reports:
        print(
            f"{tr['label']:<24} | {tr['ran']:>4} | {tr['pass']:>4} | "
            f"{tr['fail']:>4} | {tr['err']:>4} | {tr['skip']:>4} | {tr['time_s']:>8.2f}"
        )
    print("-" * 78)
    print(
        f"{'TOTAL':<24} | {total_ran:>4} | {total_pass:>4} | "
        f"{total_fail:>4} | {total_err:>4} | {total_skip:>4} | {total_time:>8.2f}"
    )
    print("=" * 78)
    exit_code = 0 if passed_all else 1
    print(f"RESULT: {'PASS' if passed_all else 'FAIL'} (exit {exit_code})")

    if args.json_report:
        report_payload = {
            "target_root": resolved_root,
            "tiers": tier_reports,
            "totals": {
                "ran": total_ran,
                "pass": total_pass,
                "fail": total_fail,
                "err": total_err,
                "skip": total_skip,
                "unexpected_success": total_unexpected_success,
                "time_s": round(total_time, 3),
                "exit_code": exit_code,
            },
            "failures": all_failures,
        }
        rp = Path(args.json_report)
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(json.dumps(report_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
