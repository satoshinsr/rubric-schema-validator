"""Command line entry point."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .checks import DEFAULT_MAX_TASKS, DEFAULT_MAX_WEIGHT, run_checks
from .loader import LoadError, load_matrix
from .report import summarise, to_markdown, to_text

EXIT_OK = 0
EXIT_FINDINGS = 1
EXIT_USAGE = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rubric-validator",
        description="Check a course assessment matrix for coverage gaps and inconsistencies.",
        epilog="Exit codes: 0 no errors, 1 errors found (or warnings with --strict), 2 input or usage problem.",
    )
    parser.add_argument("unit", type=Path, help="unit spec (.json)")
    parser.add_argument("tasks", type=Path, nargs="?", help="tasks (.csv or .json); omit if the unit file has them")
    parser.add_argument("--out", type=Path, metavar="FILE", help="write a Markdown coverage report, replacing FILE")
    parser.add_argument("--json", action="store_true", help="print a JSON summary instead of text")
    parser.add_argument(
        "--max-tasks", type=_task_limit, default=DEFAULT_MAX_TASKS, metavar="N",
        help="warn when a criterion is in more than N tasks (default %(default)s)",
    )
    parser.add_argument(
        "--max-weight", type=_weight_limit, default=DEFAULT_MAX_WEIGHT, metavar="PCT",
        help="warn when a criterion carries more than PCT%% of the total weight (default %(default)g)",
    )
    parser.add_argument("--strict", action="store_true", help="exit 1 on warnings as well as errors")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    # A Windows console may use a code page that cannot show every character in the input.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")

    try:
        if args.out and any(p and args.out.resolve() == p.resolve() for p in (args.unit, args.tasks)):
            raise LoadError("--out would overwrite an input file")
        matrix = load_matrix(args.unit, args.tasks)
    except LoadError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_USAGE

    findings = run_checks(matrix, args.max_tasks, args.max_weight)
    summary = summarise(matrix, findings, args.max_tasks, args.max_weight)

    if args.out:
        try:
            args.out.write_text(to_markdown(summary), encoding="utf-8", newline="\n")
        except OSError as exc:
            print(f"error: cannot write {args.out}: {exc.strerror or exc}", file=sys.stderr)
            return EXIT_USAGE

    for note in matrix.notes:
        print(f"note: {note}", file=sys.stderr)
    print(json.dumps(summary, indent=2) if args.json else to_text(summary))

    totals = summary["totals"]
    failed = totals["errors"] or (args.strict and totals["warnings"])
    return EXIT_FINDINGS if failed else EXIT_OK


def _task_limit(text: str) -> int:
    try:
        value = int(text)
    except ValueError:
        value = 0
    if value < 1:
        raise argparse.ArgumentTypeError("must be a whole number of 1 or more")
    return value


def _weight_limit(text: str) -> float:
    try:
        value = float(text)
    except ValueError:
        value = 0.0
    if not 0 < value <= 100:
        raise argparse.ArgumentTypeError("must be above 0 and no more than 100")
    return value
