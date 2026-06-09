"""Command-line entry point.

Modes:
  * ``--list-signals``: print every signal in a DBC (name · unit · message) and exit.
  * ``--config CONFIG``: run a saved analysis configuration (grouped plot, optional tests).
  * default: ``--log`` + ``--dbc`` -> decode, optional ``--plot`` / ``--spec`` / ``--report``.

The read/decode/plot path is fully working. Anything touching the test spec calls the
user-implemented stubs, which raise ``NotImplementedError`` until filled in.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import cast

import cantools
from cantools.database import Database

from can_eval.decode import decode_log, list_signals
from can_eval.plotting import plot_signals
from can_eval.reader import read_can_log


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="can-eval",
        description="Decode a CAN log against a DBC, plot the signals, and "
        "(once implemented) evaluate them against a test spec.",
    )
    parser.add_argument("--log", type=Path, help="CAN log (.blf/.asc/.mf4)")
    parser.add_argument("--dbc", type=Path, help="DBC database file")
    parser.add_argument("--spec", type=Path, help="YAML test spec (optional)")
    parser.add_argument("--plot", type=Path, help="Write interactive HTML plot to this path")
    parser.add_argument("--report", type=Path, help="Write JSON report to this path")
    parser.add_argument(
        "--config", type=Path, help="Run a saved analysis config (YAML) instead of --log/--dbc"
    )
    parser.add_argument(
        "--list-signals",
        action="store_true",
        help="List all signals in --dbc (name, unit, message) and exit",
    )
    return parser


def _run_list_signals(dbc: Path | None) -> int:
    if dbc is None:
        print("error: --list-signals requires --dbc", file=sys.stderr)
        return 2
    db = cast(Database, cantools.database.load_file(str(dbc)))
    for info in list_signals(db):
        print(f"{info.name}\t{info.unit or 'NoUnit'}\t{info.frame_label}")
    return 0


def _run_config(config_path: Path, plot: Path | None, report: Path | None) -> int:
    from can_eval.config import load_config
    from can_eval.pipeline import run_analysis

    config = load_config(config_path)
    # Build decode + grouped figure without touching the evaluation stubs yet.
    result = run_analysis(config, run_evaluation=False)
    s = result.stats
    print(
        f"Decoded {s.frames_decoded}/{s.frames_total} frames into {len(result.decoded)} "
        f"signals (unknown id: {s.frames_unknown_id}, failed: {s.frames_failed})."
    )
    if result.skipped_signals:
        print("Skipped (not in log): " + ", ".join(sorted(set(result.skipped_signals))))

    out = plot or Path("out.html")
    result.figure.write_html(out, include_plotlyjs="cdn")
    print(f"Wrote plot: {out}")

    if config.run_tests and config.spec_path is not None:
        try:
            _evaluate_and_report(result.decoded, config.spec_path, report)
        except NotImplementedError as exc:
            print(f"Test-case analysis skipped — not implemented yet: {exc}")
    return 0


def _evaluate_and_report(decoded, spec_path: Path, report: Path | None) -> None:  # type: ignore[no-untyped-def]
    from can_eval.evaluate import evaluate
    from can_eval.report import write_report
    from can_eval.spec import load_spec

    spec = load_spec(spec_path)
    result = evaluate(decoded, spec)
    print(f"Evaluation '{result.spec_name}': {'PASS' if result.passed else 'FAIL'}")
    if report is not None:
        write_report(result, decoded, spec, report)
        print(f"Wrote report: {report}")


def main(argv: list[str] | None = None) -> int:
    """Run the pipeline. Returns a process exit code."""
    args = _build_parser().parse_args(argv)

    if args.list_signals:
        return _run_list_signals(args.dbc)

    if args.config is not None:
        return _run_config(args.config, args.plot, args.report)

    if args.log is None or args.dbc is None:
        print("error: --log and --dbc are required (or use --config / --list-signals)", file=sys.stderr)
        return 2

    db = cast(Database, cantools.database.load_file(str(args.dbc)))
    decoded, stats = decode_log(read_can_log(args.log), db)

    print(
        f"Decoded {stats.frames_decoded}/{stats.frames_total} frames into "
        f"{len(decoded)} signals "
        f"(unknown id: {stats.frames_unknown_id}, failed: {stats.frames_failed})."
    )

    if args.plot:
        out = plot_signals(decoded, args.plot, title=f"{args.log.name} signals")
        print(f"Wrote plot: {out}")

    if args.spec:
        try:
            _evaluate_and_report(decoded, args.spec, args.report)
        except NotImplementedError as exc:
            print(f"Test-case analysis skipped — not implemented yet: {exc}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
