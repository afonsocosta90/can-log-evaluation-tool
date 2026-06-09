"""Pass/fail evaluation of decoded signals against a test spec."""

from __future__ import annotations

import operator
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from can_eval.models import DecodedLog, SignalSeries
from can_eval.spec import (
    Check,
    RangeCheck,
    RateOfChangeCheck,
    SignalCriteria,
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

    @property
    def failed_checks(self) -> list[CheckResult]:
        """The checks that did not pass."""
        return [c for c in self.checks if not c.passed]


# Comparison operators for time-in-state predicates (work element-wise on numpy arrays).
_PREDICATES: dict[str, Callable[[Any, Any], Any]] = {
    "<": operator.lt,
    "<=": operator.le,
    ">": operator.gt,
    ">=": operator.ge,
    "==": operator.eq,
    "!=": operator.ne,
}


def evaluate(decoded: DecodedLog, spec: TestSpec) -> EvaluationResult:
    """Evaluate every signal criterion in ``spec`` against ``decoded``.

    For each :class:`~can_eval.spec.SignalCriteria` the matching
    :class:`~can_eval.models.SignalSeries` is looked up; a missing signal fails all of its
    checks with a clear note. The overall result passes iff every individual check passes.

    Args:
        decoded: The decoded signal time-series.
        spec: The parsed test spec.

    Returns:
        An :class:`EvaluationResult` with one :class:`CheckResult` per check.
    """
    results: list[CheckResult] = []
    for criteria in spec.signals:
        series = decoded.get(criteria.signal)
        if series is None:
            results.extend(_missing_signal_results(criteria))
            continue
        results.extend(run_check(series, check) for check in criteria.checks)

    passed = all(r.passed for r in results)
    return EvaluationResult(spec_name=spec.name, passed=passed, checks=results)


def _missing_signal_results(criteria: SignalCriteria) -> list[CheckResult]:
    """All checks for a signal that is absent from the decoded log -> failures."""
    if not criteria.checks:
        return [CheckResult(criteria.signal, "presence", False, "signal not found in log")]
    return [
        CheckResult(criteria.signal, _CHECK_KIND[type(check)], False, "signal not found in log")
        for check in criteria.checks
    ]


def _check_threshold(series: SignalSeries, check: ThresholdCheck) -> CheckResult:
    """Pass iff every sample stays on the allowed side of an absolute bound."""
    values = series.values
    if values.size == 0:
        return CheckResult(series.name, "threshold", False, "no samples to evaluate")

    if check.direction == "max":
        ok = values <= check.bound if check.inclusive else values < check.bound
        limit = f"<= {check.bound}" if check.inclusive else f"< {check.bound}"
        worst_idx = int(np.argmax(values))
    else:
        ok = values >= check.bound if check.inclusive else values > check.bound
        limit = f">= {check.bound}" if check.inclusive else f"> {check.bound}"
        worst_idx = int(np.argmin(values))

    unit = f" {series.unit}" if series.unit else ""
    if bool(ok.all()):
        return CheckResult(
            series.name, "threshold", True, f"all {values.size} samples {limit}{unit}"
        )
    n_bad = int((~ok).sum())
    detail = (
        f"{n_bad}/{values.size} samples violate {limit}; "
        f"worst {values[worst_idx]:g}{unit} at t={series.times[worst_idx]:.3f}s"
    )
    return CheckResult(series.name, "threshold", False, detail)


def _check_range(series: SignalSeries, check: RangeCheck) -> CheckResult:
    """Pass iff every sample lies within ``[low, high]``."""
    values = series.values
    if values.size == 0:
        return CheckResult(series.name, "range", False, "no samples to evaluate")

    if check.inclusive:
        ok = (values >= check.low) & (values <= check.high)
        span = f"[{check.low}, {check.high}]"
    else:
        ok = (values > check.low) & (values < check.high)
        span = f"({check.low}, {check.high})"

    unit = f" {series.unit}" if series.unit else ""
    if bool(ok.all()):
        return CheckResult(series.name, "range", True, f"all {values.size} samples in {span}{unit}")
    bad = values[~ok]
    n_bad = int(bad.size)
    extreme = bad[int(np.argmax(np.abs(bad - np.clip(bad, check.low, check.high))))]
    return CheckResult(
        series.name,
        "range",
        False,
        f"{n_bad}/{values.size} samples outside {span}{unit}; e.g. {extreme:g}{unit}",
    )


def _check_rate_of_change(series: SignalSeries, check: RateOfChangeCheck) -> CheckResult:
    """Pass iff ``|d(value)/d(time)|`` never exceeds the limit."""
    values, times = series.values, series.times
    if values.size < 2:
        return CheckResult(
            series.name, "rate_of_change", True, "fewer than 2 samples; rate not evaluated"
        )

    dt = np.diff(times)
    dv = np.diff(values)
    valid = dt > 0
    if not bool(valid.any()):
        return CheckResult(
            series.name, "rate_of_change", True, "no positive time steps; rate not evaluated"
        )

    rates = np.abs(dv[valid] / dt[valid])
    max_idx = int(np.argmax(rates))
    max_rate = float(rates[max_idx])
    # Map back to the timestamp of the offending step.
    step_time = float(times[1:][valid][max_idx])
    unit = f"{series.unit}/s" if series.unit else "/s"

    passed = max_rate <= check.max_per_second
    detail = (
        f"max |rate| {max_rate:.4g} {unit} "
        f"({'<=' if passed else '>'} limit {check.max_per_second} {unit}) at t={step_time:.3f}s"
    )
    return CheckResult(series.name, "rate_of_change", passed, detail)


def _check_time_in_state(series: SignalSeries, check: TimeInStateCheck) -> CheckResult:
    """Pass iff the time-in-state condition (reach-within / hold-for) holds."""
    values, times = series.values, series.times
    if values.size == 0:
        return CheckResult(series.name, "time_in_state", False, "no samples to evaluate")

    cond = _PREDICATES[check.predicate](values, check.value)
    state = f"{check.predicate} {check.value}"
    parts: list[str] = []
    passed = True

    if check.within_seconds is not None:
        reached = cond & (times <= check.within_seconds)
        ok = bool(reached.any())
        passed = passed and ok
        if cond.any():
            first_t = float(times[np.argmax(cond)])
            parts.append(
                f"first '{state}' at t={first_t:.3f}s "
                f"({'<=' if ok else '>'} within {check.within_seconds}s)"
            )
        else:
            parts.append(f"never reached '{state}' (needed within {check.within_seconds}s)")

    if check.for_at_least_seconds is not None:
        longest = _longest_true_run_seconds(times, cond)
        ok = longest >= check.for_at_least_seconds
        passed = passed and ok
        parts.append(
            f"longest continuous '{state}' {longest:.3f}s "
            f"({'>=' if ok else '<'} required {check.for_at_least_seconds}s)"
        )

    if check.within_seconds is None and check.for_at_least_seconds is None:
        ok = bool(cond.all())
        passed = passed and ok
        n_bad = int((~cond).sum())
        parts.append(f"'{state}' for whole run" if ok else f"'{state}' failed on {n_bad} sample(s)")

    return CheckResult(series.name, "time_in_state", passed, "; ".join(parts))


def _longest_true_run_seconds(times: np.ndarray, cond: np.ndarray) -> float:
    """Longest duration (seconds) of a contiguous run of ``True`` in ``cond``."""
    longest = 0.0
    start: int | None = None
    for i, flag in enumerate(cond):
        if flag and start is None:
            start = i
        elif not flag and start is not None:
            longest = max(longest, float(times[i - 1] - times[start]))
            start = None
    if start is not None:
        longest = max(longest, float(times[-1] - times[start]))
    return longest


# Dispatch a check to its handler / kind label by type.
_CHECK_DISPATCH: dict[type, Callable[[SignalSeries, Any], CheckResult]] = {
    ThresholdCheck: _check_threshold,
    RangeCheck: _check_range,
    RateOfChangeCheck: _check_rate_of_change,
    TimeInStateCheck: _check_time_in_state,
}
_CHECK_KIND: dict[type, str] = {
    ThresholdCheck: "threshold",
    RangeCheck: "range",
    RateOfChangeCheck: "rate_of_change",
    TimeInStateCheck: "time_in_state",
}


def run_check(series: SignalSeries, check: Check) -> CheckResult:
    """Dispatch a single check to its handler by type."""
    return _CHECK_DISPATCH[type(check)](series, check)
