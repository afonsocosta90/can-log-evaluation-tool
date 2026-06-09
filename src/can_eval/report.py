"""JSON report writer.

STUB MODULE — part of the work you are implementing yourself.
"""

from __future__ import annotations

from pathlib import Path

from can_eval.evaluate import EvaluationResult
from can_eval.models import DecodedLog
from can_eval.spec import TestSpec


def write_report(
    result: EvaluationResult,
    decoded: DecodedLog,
    spec: TestSpec,
    path: str | Path,
) -> None:
    """Serialize an evaluation result to a JSON report file.

    STUB — implement this. Suggested JSON shape::

        {
          "spec": "<spec name>",
          "passed": true,
          "summary": {"checks_total": N, "checks_failed": M},
          "checks": [
            {"signal": "...", "check_kind": "threshold", "passed": false, "detail": "..."}
          ]
        }

    You may also want to include log metadata (signals present, duration) from ``decoded``.

    Args:
        result: The aggregated evaluation outcome.
        decoded: The decoded signals (for optional metadata in the report).
        spec: The test spec that was evaluated.
        path: Destination ``.json`` path.

    Raises:
        NotImplementedError: Always, until implemented.
    """
    raise NotImplementedError(
        "TODO: serialize `result` (and optional metadata from `decoded`/`spec`) to JSON at `path`."
    )
