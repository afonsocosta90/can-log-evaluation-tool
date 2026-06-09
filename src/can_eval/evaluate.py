"""Pass/fail evaluation of decoded signals against a test spec.

STUB MODULE — this is the core logic you are implementing yourself. The result
dataclasses give you a typed shape to populate; the functions are left as
``NotImplementedError`` stubs.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from can_eval.models import DecodedLog, SignalSeries
from can_eval.spec import (
    Check,
    RangeCheck,
    RateOfChangeCheck,
    TestSpec,
    ThresholdCheck,
    TimeInStateCheck,
)


@dataclass
class CheckResult:
    """Outcome of a single check applied to a single signal.

    Attributes:
        signal: Name of the signal that was checked.
        check_kind: Short label for the kind of check (e.g. ``"threshold"``).
        passed: Whether the check passed.
        detail: Human-readable explanation (e.g. the offending value and time).
    """

    signal: str
    check_kind: str
    passed: bool
    detail: str = ""


@dataclass
class EvaluationResult:
    """Aggregate result of evaluating a whole spec against a decoded log."""

    spec_name: str
    passed: bool = False
    checks: list[CheckResult] = field(default_factory=list)


def evaluate(decoded: DecodedLog, spec: TestSpec) -> EvaluationResult:
    """Evaluate every signal criterion in ``spec`` against ``decoded``.

    STUB — implement this. Suggested approach: for each :class:`~can_eval.spec.SignalCriteria`,
    look up the matching :class:`~can_eval.models.SignalSeries` in ``decoded`` (handle the
    missing-signal case), dispatch each check to the right ``_check_*`` helper below, collect
    the :class:`CheckResult` objects, and set ``passed`` to ``all(...)``.

    Raises:
        NotImplementedError: Always, until implemented.
    """
    raise NotImplementedError(
        "TODO: evaluate each SignalCriteria in `spec` against `decoded` and aggregate "
        "into an EvaluationResult."
    )


def _check_threshold(series: SignalSeries, check: ThresholdCheck) -> CheckResult:
    """Pass iff every sample stays on the allowed side of an absolute bound. STUB."""
    raise NotImplementedError("TODO: implement absolute-threshold check.")


def _check_range(series: SignalSeries, check: RangeCheck) -> CheckResult:
    """Pass iff every sample lies within [low, high]. STUB."""
    raise NotImplementedError("TODO: implement valid-range check.")


def _check_rate_of_change(series: SignalSeries, check: RateOfChangeCheck) -> CheckResult:
    """Pass iff |d(value)/d(time)| never exceeds the limit. STUB.

    Hint: ``numpy.diff(series.values) / numpy.diff(series.times)`` (guard against zero/dup
    timestamps).
    """
    raise NotImplementedError("TODO: implement rate-of-change check.")


def _check_time_in_state(series: SignalSeries, check: TimeInStateCheck) -> CheckResult:
    """Pass iff the time-in-state condition (reach-within / hold-for) holds. STUB."""
    raise NotImplementedError("TODO: implement time-in-state check.")


# Dispatch table you can use from `evaluate` once the helpers above are implemented.
_CHECK_DISPATCH: dict[type, Callable[[SignalSeries, Any], CheckResult]] = {
    ThresholdCheck: _check_threshold,
    RangeCheck: _check_range,
    RateOfChangeCheck: _check_rate_of_change,
    TimeInStateCheck: _check_time_in_state,
}


def run_check(series: SignalSeries, check: Check) -> CheckResult:
    """Dispatch a single check to its handler by type. STUB-dependent.

    Works once the ``_check_*`` helpers are implemented; the dispatch wiring itself is done.
    """
    handler = _CHECK_DISPATCH[type(check)]
    return handler(series, check)
