"""Tests for the pass/fail evaluation checks and aggregation."""

from __future__ import annotations

import numpy as np

from can_eval.evaluate import evaluate, run_check
from can_eval.models import SignalSeries
from can_eval.spec import (
    RangeCheck,
    RateOfChangeCheck,
    SignalCriteria,
    TestSpec,
    ThresholdCheck,
    TimeInStateCheck,
)


def _series(values: list[float], times: list[float] | None = None, unit: str = "degC") -> SignalSeries:
    t = np.asarray(times if times is not None else range(len(values)), dtype=float)
    return SignalSeries("S", t, np.asarray(values, dtype=float), unit, "Msg")


def test_threshold_max() -> None:
    s = _series([10, 20, 30])
    assert run_check(s, ThresholdCheck(bound=35, direction="max")).passed
    fail = run_check(s, ThresholdCheck(bound=25, direction="max"))
    assert not fail.passed and "violate" in fail.detail


def test_threshold_min_exclusive() -> None:
    s = _series([10, 20, 30])
    assert not run_check(s, ThresholdCheck(bound=10, direction="min", inclusive=False)).passed
    assert run_check(s, ThresholdCheck(bound=10, direction="min", inclusive=True)).passed


def test_range() -> None:
    assert run_check(_series([0, 50, 100]), RangeCheck(low=0, high=100)).passed
    assert not run_check(_series([0, 50, 150]), RangeCheck(low=0, high=100)).passed


def test_rate_of_change() -> None:
    s = _series([0, 10, 12], times=[0, 1, 2])  # rates: 10/s then 2/s
    assert not run_check(s, RateOfChangeCheck(max_per_second=5)).passed
    assert run_check(s, RateOfChangeCheck(max_per_second=20)).passed


def test_rate_of_change_too_few_samples() -> None:
    # A single sample cannot have a rate; treated as a (vacuous) pass.
    assert run_check(_series([42], times=[0]), RateOfChangeCheck(max_per_second=1)).passed


def test_time_in_state_within() -> None:
    s = _series([0, 0, 50, 50], times=[0, 1, 2, 3])
    reach = TimeInStateCheck(predicate=">=", value=45, within_seconds=2.5)
    assert run_check(s, reach).passed
    too_late = TimeInStateCheck(predicate=">=", value=45, within_seconds=1.5)
    assert not run_check(s, too_late).passed


def test_time_in_state_for_at_least() -> None:
    s = _series([50, 50, 50, 0], times=[0, 1, 2, 3])  # '>=45' holds for 2s (t0..t2)
    assert run_check(s, TimeInStateCheck(predicate=">=", value=45, for_at_least_seconds=1.5)).passed
    assert not run_check(
        s, TimeInStateCheck(predicate=">=", value=45, for_at_least_seconds=2.5)
    ).passed


def test_time_in_state_whole_run() -> None:
    s = _series([10, 20, 30])
    assert run_check(s, TimeInStateCheck(predicate="<=", value=100)).passed
    assert not run_check(s, TimeInStateCheck(predicate="<=", value=25)).passed


def test_evaluate_aggregates_and_flags_missing_signal() -> None:
    decoded = {"Temp": _series([10, 20, 30])}
    spec = TestSpec(
        name="demo",
        signals=[
            SignalCriteria("Temp", [ThresholdCheck(bound=100, direction="max")]),  # pass
            SignalCriteria("Ghost", [RangeCheck(low=0, high=1)]),  # missing -> fail
        ],
    )
    result = evaluate(decoded, spec)
    assert not result.passed
    assert len(result.checks) == 2
    assert len(result.failed_checks) == 1
    missing = result.failed_checks[0]
    assert missing.signal == "Ghost" and "not found" in missing.detail


def test_evaluate_all_pass() -> None:
    decoded = {"Temp": _series([10, 20, 30])}
    spec = TestSpec("ok", [SignalCriteria("Temp", [ThresholdCheck(bound=100, direction="max")])])
    assert evaluate(decoded, spec).passed
