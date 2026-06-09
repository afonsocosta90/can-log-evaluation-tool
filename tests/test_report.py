"""Tests for the JSON report writer."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from can_eval.evaluate import evaluate
from can_eval.models import SignalSeries
from can_eval.report import write_report
from can_eval.spec import RangeCheck, SignalCriteria, TestSpec, ThresholdCheck


def test_write_report(tmp_path: Path) -> None:
    t = np.array([0.0, 1.0, 2.0])
    decoded = {"Temp": SignalSeries("Temp", t, np.array([10.0, 20.0, 30.0]), "degC", "Msg")}
    spec = TestSpec(
        name="demo",
        signals=[
            SignalCriteria("Temp", [ThresholdCheck(bound=100, direction="max")]),  # pass
            SignalCriteria("Ghost", [RangeCheck(low=0, high=1)]),  # fail (missing)
        ],
    )
    result = evaluate(decoded, spec)

    out = write_report(result, decoded, spec, tmp_path / "report.json")
    assert out.exists()

    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["spec"] == "demo"
    assert data["passed"] is False
    assert data["summary"] == {"checks_total": 2, "checks_failed": 1}
    assert data["log"]["signals_decoded"] == 1
    assert data["log"]["duration_s"] == 2.0
    assert len(data["checks"]) == 2
    assert {c["check_kind"] for c in data["checks"]} == {"threshold", "range"}
