"""JSON report writer."""

from __future__ import annotations

import json
from pathlib import Path

from can_eval.evaluate import EvaluationResult
from can_eval.models import DecodedLog
from can_eval.spec import TestSpec


def write_report(
    result: EvaluationResult,
    decoded: DecodedLog,
    spec: TestSpec,
    path: str | Path,
) -> Path:
    """Serialize an evaluation result to a JSON report file.

    The report captures the overall verdict, a pass/fail summary, a little log metadata, and
    the per-check breakdown. Shape::

        {
          "spec": "<spec name>",
          "passed": true,
          "summary": {"checks_total": N, "checks_failed": M},
          "log": {"signals_decoded": K, "duration_s": T},
          "checks": [
            {"signal": "...", "check_kind": "threshold", "passed": false, "detail": "..."}
          ]
        }

    Args:
        result: The aggregated evaluation outcome.
        decoded: The decoded signals (used for log metadata).
        spec: The test spec that was evaluated (unused fields reserved for future metadata).
        path: Destination ``.json`` path.

    Returns:
        The path written to.
    """
    data = {
        "spec": result.spec_name,
        "passed": result.passed,
        "summary": {
            "checks_total": len(result.checks),
            "checks_failed": len(result.failed_checks),
        },
        "log": {
            "signals_decoded": len(decoded),
            "duration_s": _log_duration_s(decoded),
        },
        "checks": [
            {
                "signal": c.signal,
                "check_kind": c.check_kind,
                "passed": c.passed,
                "detail": c.detail,
            }
            for c in result.checks
        ],
    }

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)
    return path


def _log_duration_s(decoded: DecodedLog) -> float:
    """Wall-clock span of the log in seconds (max last-timestamp across all signals)."""
    last = [float(s.times[-1]) for s in decoded.values() if s.times.size]
    return max(last) if last else 0.0
