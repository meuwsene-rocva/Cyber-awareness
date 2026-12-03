#!/usr/bin/env python3
"""Executable opaque-box E2E CLI test runner for Cyber Awareness MBO (N1-N4).

Usage examples:
    python3 tests/e2e/run_e2e.py --self-test -v
    python3 tests/e2e/run_e2e.py --self-test --scope "test_tier[12]_*.py"
    python3 tests/e2e/run_e2e.py --list
    python3 tests/e2e/run_e2e.py --verify-counts
    python3 tests/e2e/run_e2e.py --tier 1 --tier 2 -v
    python3 tests/e2e/run_e2e.py --all --root /path/to/checkout -v
"""

from __future__ import annotations

import argparse
import fnmatch
import importlib
import os
from pathlib import Path
import sys
import traceback
from typing import Any, Sequence
import unittest

E2E_DIR: Path = Path(__file__).resolve().parent
REPO_ROOT: Path = E2E_DIR.parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

SELFTEST_FILENAME: str = "test_harness_selftest.py"
SORTED_AREAS: tuple[str, ...] = tuple(f"A{i}" for i in range(1, 10))


def _iter_test_cases(suite: unittest.TestSuite) -> list[unittest.TestCase]:
    cases: list[unittest.TestCase] = []
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            cases.extend(_iter_test_cases(item))
        elif isinstance(item, unittest.TestCase):
            cases.append(item)
    return cases


def _check_syntax_and_import(py_files: Sequence[Path]) -> list[str]:
    """Compile (in-memory, zero .pyc side effects) and import target `tests/e2e/*.py` modules."""
    errors: list[str] = []
    seen: set[Path] = set()
    for path in py_files:
        resolved = path.resolve()
        if resolved in seen or not resolved.is_file():
            continue
        seen.add(resolved)
        try:
            source = resolved.read_text(encoding="utf-8")
            compile(source, str(resolved), "exec")
        except Exception as exc:
            errors.append(f"Syntax error in {resolved.name}: {exc}")
            continue

        if resolved.name in {"run_e2e.py", "__init__.py"}:
            continue
        mod_name = f"tests.e2e.{resolved.stem}"
        try:
            if mod_name in sys.modules:
                importlib.reload(sys.modules[mod_name])
            else:
                importlib.import_module(mod_name)
        except Exception as exc:
            tb = traceback.format_exc(limit=3).strip()
            errors.append(f"Import error in {mod_name}: {exc}\n{tb}")
    return errors


def discover_e2e_tests(
    *,
    scope: str | None = None,
) -> tuple[list[dict[str, Any]], list[str], list[str]]:
    """Discover Tier 1-4 tests under `tests/e2e/test_*.py` (strictly excluding selftest).

    Returns `(records, untagged_ids, import_errors)`.
    """
    from tests.e2e.helpers import VALID_AREAS, VALID_TIERS

    records: list[dict[str, Any]] = []
    untagged: list[str] = []
    import_errors: list[str] = []

    candidates = sorted(
        p
        for p in E2E_DIR.glob("test_*.py")
        if p.is_file() and p.name != SELFTEST_FILENAME
    )
    if scope is not None:
        candidates = [p for p in candidates if fnmatch.fnmatch(p.name, scope)]

    loader = unittest.defaultTestLoader
    for path in candidates:
        mod_name = f"tests.e2e.{path.stem}"
        try:
            source = path.read_text(encoding="utf-8")
            compile(source, str(path), "exec")
            mod = importlib.import_module(mod_name)
        except Exception as exc:
            import_errors.append(f"{path.name}: {exc}")
            continue

        suite = loader.loadTestsFromModule(mod)
        for tc in _iter_test_cases(suite):
            method = getattr(tc, tc._testMethodName, None)
            tier = getattr(method, "_e2e_tier", None)
            area = getattr(method, "_e2e_area", None)
            features = getattr(method, "_e2e_features", None)
            if (
                isinstance(tier, bool)
                or not isinstance(tier, int)
                or tier not in VALID_TIERS
                or not isinstance(area, str)
                or area not in VALID_AREAS
                or not features
            ):
                untagged.append(tc.id())
            else:
                records.append(
                    {
                        "id": tc.id(),
                        "file": path.name,
                        "tier": tier,
                        "area": area,
                        "features": tuple(features),
                        "case": tc,
                    }
                )
    return records, untagged, import_errors


def evaluate_count_thresholds(
    discovered_tests: Any,
    *,
    untagged: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Re-export pure count-threshold evaluator from `tests.e2e.helpers`."""
    from tests.e2e.helpers import evaluate_count_thresholds as _eval

    return _eval(discovered_tests, untagged=untagged)


def _format_matrix(eval_result: dict[str, Any], *, show_thresholds: bool = False) -> str:
    from tests.e2e.helpers import (
        MIN_PER_AREA_TIER12,
        MIN_TOTAL_TESTS,
        TIER_COUNT_THRESHOLDS,
    )

    by_tier = eval_result["by_tier"]
    by_ta = eval_result["by_tier_area"]

    header_cells = ["Tier"] + list(SORTED_AREAS) + ["Total"]
    if show_thresholds:
        header_cells.append("Status")

    col_widths = [6] + [4] * len(SORTED_AREAS) + [6]
    if show_thresholds:
        col_widths.append(16)

    def fmt_row(cells: Sequence[str]) -> str:
        return " | ".join(str(c).rjust(w) if i > 0 else str(c).ljust(w) for i, (c, w) in enumerate(zip(cells, col_widths)))

    lines = [
        fmt_row(header_cells),
        "-+-".join("-" * w for w in col_widths),
    ]
    for t in (1, 2, 3, 4):
        req = TIER_COUNT_THRESHOLDS[t]
        row = [f"Tier {t}"] + [str(by_ta[t][a]) for a in SORTED_AREAS] + [str(by_tier[t])]
        if show_thresholds:
            ok_t = by_tier[t] >= req and (
                t not in (1, 2) or all(by_ta[t][a] >= MIN_PER_AREA_TIER12 for a in SORTED_AREAS)
            )
            tag = "PASS" if ok_t else "FAIL"
            row.append(f"[{tag}] (>={req})")
        lines.append(fmt_row(row))

    lines.append("-+-".join("-" * w for w in col_widths))
    area_totals = [str(sum(by_ta[t][a] for t in (1, 2, 3, 4))) for a in SORTED_AREAS]
    total_row = ["Total"] + area_totals + [str(eval_result["total"])]
    if show_thresholds:
        tag = "PASS" if eval_result["ok"] else "FAIL"
        total_row.append(f"[{tag}] (>={MIN_TOTAL_TESTS})")
    lines.append(fmt_row(total_row))
    return "\n".join(lines)


def _run_suite(
    suite: unittest.TestSuite,
    *,
    label: str,
    verbose: bool,
    failfast: bool,
) -> bool:
    verbosity = 2 if verbose else 1
    runner = unittest.TextTestRunner(
        stream=sys.stdout,
        verbosity=verbosity,
        failfast=failfast,
    )
    result = runner.run(suite)
    exp_failures = len(result.expectedFailures)
    unexp_successes = len(result.unexpectedSuccesses)
    passed = max(
        0,
        result.testsRun
        - len(result.failures)
        - len(result.errors)
        - len(result.skipped)
        - exp_failures
        - unexp_successes,
    )
    print(
        f"\n[{label}] Ran: {result.testsRun} | Passed: {passed} | "
        f"Failed: {len(result.failures)} | Errors: {len(result.errors)} | "
        f"Skipped: {len(result.skipped)} | ExpectedFailures: {exp_failures}"
    )
    if result.testsRun == 0:
        print(f"[{label}] FAIL: 0 tests executed (empty selection is forbidden).", file=sys.stderr)
        return False
    if result.skipped:
        print(
            f"[{label}] FAIL: {len(result.skipped)} test(s) were skipped (skips are forbidden).",
            file=sys.stderr,
        )
        return False
    if exp_failures > 0:
        print(
            f"[{label}] FAIL: {exp_failures} test(s) marked expectedFailure (expectedFailure is forbidden).",
            file=sys.stderr,
        )
        return False
    return result.wasSuccessful()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="run_e2e.py",
        description="Opaque-box E2E test runner for Cyber Awareness MBO (Niveaus 1-4).",
    )
    parser.add_argument(
        "--tier",
        action="append",
        type=int,
        choices=[1, 2, 3, 4],
        help="Run tests for specified tier (repeatable: --tier 1 --tier 2).",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Select all 4 E2E tiers (1, 2, 3, 4).",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run syntax/import checks over scoped tests/e2e/*.py and execute harness self-tests.",
    )
    parser.add_argument(
        "--verify-counts",
        action="store_true",
        help="Verify Tier 1-4 and per-area A1-A9 test count thresholds (exits non-zero if unmet).",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List discovered Tier 1-4 tests and Tier x Area matrix without running browser tests.",
    )
    parser.add_argument(
        "--area",
        action="append",
        choices=list(SORTED_AREAS),
        help="Filter Tier 1-4 tests by feature area A1..A9 (repeatable).",
    )
    parser.add_argument(
        "--scope",
        type=str,
        default=None,
        help='Glob pattern (e.g. "test_tier[12]_*.py") scoping --self-test/--list/--tier discovery.',
    )
    parser.add_argument(
        "--root",
        type=str,
        default=None,
        help="Override target project root (sets CYBER_E2E_ROOT before importing test modules).",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable verbose unittest output.",
    )
    parser.add_argument(
        "--failfast",
        action="store_true",
        help="Stop on first test failure or error.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    has_action = any(
        [args.self_test, args.verify_counts, args.list, bool(args.tier), args.all]
    )
    if not has_action:
        parser.print_usage(sys.stderr)
        print(
            "Error: specify at least one action (--self-test, --list, --verify-counts, --tier N, or --all).",
            file=sys.stderr,
        )
        return 2

    if args.root:
        os.environ["CYBER_E2E_ROOT"] = str(Path(args.root).resolve())

    # Import helpers strictly AFTER setting CYBER_E2E_ROOT
    from tests.e2e.helpers import get_project_root

    overall_ok = True

    # 1. Self-test mode
    if args.self_test:
        print(f"=== E2E Harness Self-Test (root={get_project_root()}) ===")
        core_files = [
            E2E_DIR / "helpers.py",
            E2E_DIR / "run_e2e.py",
            E2E_DIR / SELFTEST_FILENAME,
        ]
        all_py = sorted(p for p in E2E_DIR.glob("*.py") if p.is_file())
        files_to_check: list[Path] | None = None
        if args.scope is not None:
            scoped_py = [p for p in all_py if fnmatch.fnmatch(p.name, args.scope)]
            if not scoped_py:
                print(
                    f"FAIL: --scope '{args.scope}' matched 0 files under tests/e2e/",
                    file=sys.stderr,
                )
                overall_ok = False
            else:
                files_to_check = core_files + scoped_py
        else:
            files_to_check = core_files + all_py

        if files_to_check is not None:
            check_errors = _check_syntax_and_import(files_to_check)
            if check_errors:
                print("Syntax/Import check FAILED:", file=sys.stderr)
                for err in check_errors:
                    print(f"  - {err}", file=sys.stderr)
                overall_ok = False
            else:
                checked_names = sorted({p.name for p in files_to_check if p.is_file()})
                print(f"Syntax & import check OK ({len(checked_names)} file(s)): {', '.join(checked_names)}")
                selftest_suite = unittest.defaultTestLoader.loadTestsFromName(
                    "tests.e2e.test_harness_selftest"
                )
                if not _run_suite(
                    selftest_suite,
                    label="SELF-TEST",
                    verbose=args.verbose,
                    failfast=args.failfast,
                ):
                    overall_ok = False

    # 2. Verify counts mode (always audits full Tier 1-4 suite, excluding selftest)
    if args.verify_counts:
        print("\n=== E2E Tier 1-4 Count Threshold Verification ===")
        records, untagged, import_errors = discover_e2e_tests(scope=None)
        if import_errors:
            print("Discovery import errors:", file=sys.stderr)
            for err in import_errors:
                print(f"  - {err}", file=sys.stderr)
            overall_ok = False
        eval_res = evaluate_count_thresholds(records, untagged=untagged)
        print(_format_matrix(eval_res, show_thresholds=True))
        if not eval_res["ok"]:
            print("\nCount threshold failures:", file=sys.stderr)
            for fail in eval_res["failures"]:
                print(f"  - {fail}", file=sys.stderr)
            overall_ok = False
        else:
            print("\nAll Tier 1-4 and per-area A1-A9 count thresholds PASSED.")

    # 3. List and/or Execute Tier 1-4 tests
    wants_tier_discovery = args.list or bool(args.tier) or args.all
    if wants_tier_discovery:
        records, untagged, import_errors = discover_e2e_tests(scope=args.scope)
        if import_errors:
            print("Discovery import errors:", file=sys.stderr)
            for err in import_errors:
                print(f"  - {err}", file=sys.stderr)
            overall_ok = False
        if untagged:
            print(
                f"ERROR: Found {len(untagged)} untagged Tier 1-4 test method(s) missing @e2e_meta:",
                file=sys.stderr,
            )
            for uid in untagged:
                print(f"  - {uid}", file=sys.stderr)
            overall_ok = False

        selected_tiers = (
            {1, 2, 3, 4}
            if args.all or not args.tier
            else set(args.tier)
        )
        selected_areas = set(args.area) if args.area else set(SORTED_AREAS)
        filtered = [
            rec
            for rec in records
            if rec["tier"] in selected_tiers and rec["area"] in selected_areas
        ]

        if args.list:
            print(f"\n=== E2E Discovered Tests (root={get_project_root()}) ===")
            eval_res = evaluate_count_thresholds(filtered)
            print(_format_matrix(eval_res, show_thresholds=False))
            if filtered:
                print("\nTest IDs:")
                for rec in filtered:
                    feats = ",".join(rec["features"])
                    print(f"  [T{rec['tier']}][{rec['area']}][{feats}] {rec['id']}")
            else:
                print("\n(0 Tier 1-4 tests discovered in current selection)")

        # Execute when --tier or --all was passed (unless --list-only without execution?
        # Note: if user passes `--list --tier 1 --tier 2`, SCOPE.md line 115 uses `--list --tier 1 --tier 2`
        # strictly to list filtered tiers without launching browsers!)
        if (bool(args.tier) or args.all) and not args.list:
            print(
                f"\n=== Running E2E Tiers {sorted(selected_tiers)} "
                f"(areas={sorted(selected_areas)}, root={get_project_root()}) ==="
            )
            if not filtered:
                print(
                    "FAIL: No tests matched the requested tier/area/scope selection.",
                    file=sys.stderr,
                )
                overall_ok = False
            else:
                suite = unittest.TestSuite([rec["case"] for rec in filtered])
                if not _run_suite(
                    suite,
                    label=f"E2E-TIERS-{','.join(str(t) for t in sorted(selected_tiers))}",
                    verbose=args.verbose,
                    failfast=args.failfast,
                ):
                    overall_ok = False

    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
