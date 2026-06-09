"""Tests for YAML test-spec parsing."""

from __future__ import annotations

from pathlib import Path

import pytest

from can_eval.spec import (
    RangeCheck,
    RateOfChangeCheck,
    SpecError,
    ThresholdCheck,
    TimeInStateCheck,
    load_spec,
)

_EXAMPLE_SPEC = Path(__file__).resolve().parents[1] / "examples" / "spec.example.yaml"


def test_load_example_spec() -> None:
    spec = load_spec(_EXAMPLE_SPEC)
    assert spec.name
    assert spec.signals

    all_checks = [c for crit in spec.signals for c in crit.checks]
    kinds = {type(c) for c in all_checks}
    # The example exercises every check type.
    assert kinds == {ThresholdCheck, RangeCheck, RateOfChangeCheck, TimeInStateCheck}

    thresholds = [c for c in all_checks if isinstance(c, ThresholdCheck)]
    assert any(t.direction == "max" for t in thresholds)


def test_unknown_check_type(tmp_path: Path) -> None:
    spec = tmp_path / "bad.yaml"
    spec.write_text(
        "name: x\nsignals:\n  - signal: S\n    checks:\n      - type: bogus\n",
        encoding="utf-8",
    )
    with pytest.raises(SpecError, match="Unknown check type"):
        load_spec(spec)


def test_missing_signal_key(tmp_path: Path) -> None:
    spec = tmp_path / "bad.yaml"
    spec.write_text("name: x\nsignals:\n  - checks: []\n", encoding="utf-8")
    with pytest.raises(SpecError, match="needs a 'signal' key"):
        load_spec(spec)


def test_time_in_state_optional_fields(tmp_path: Path) -> None:
    spec = tmp_path / "t.yaml"
    spec.write_text(
        "name: t\nsignals:\n"
        "  - signal: S\n    checks:\n"
        "      - type: time_in_state\n        predicate: '>='\n        value: 45\n"
        "        within_seconds: 120\n",
        encoding="utf-8",
    )
    parsed = load_spec(spec)
    check = parsed.signals[0].checks[0]
    assert isinstance(check, TimeInStateCheck)
    assert check.within_seconds == 120.0
    assert check.for_at_least_seconds is None
