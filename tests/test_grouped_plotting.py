"""Tests for group-aware, per-unit stacked plotting."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from can_eval.models import SignalSeries
from can_eval.plotting import build_grouped_figure, plot_grouped


def _series(name: str, unit: str) -> SignalSeries:
    t = np.linspace(0.0, 5.0, 10)
    return SignalSeries(name, t, t, unit, "Msg")


def _decoded() -> dict[str, SignalSeries]:
    return {
        "TempA": _series("TempA", "degC"),
        "TempB": _series("TempB", "degC"),
        "Volt": _series("Volt", "V"),
    }


def _count_axes(fig: object, prefix: str) -> int:
    return sum(1 for key in fig.layout if key.startswith(prefix))  # type: ignore[attr-defined]


def test_one_row_per_group_unit() -> None:
    decoded = _decoded()
    groups = {
        "Temperatures": ["TempA", "TempB"],  # 1 unit  -> 1 row
        "Powertrain": ["Volt", "TempA"],     # 2 units -> 2 rows
    }
    fig, skipped = build_grouped_figure(decoded, groups)

    assert skipped == []
    # 3 stacked sub-charts in total.
    assert _count_axes(fig, "yaxis") == 3
    # 2 + 2 traces placed.
    assert len(fig.data) == 4


def test_missing_signals_are_skipped() -> None:
    decoded = _decoded()
    fig, skipped = build_grouped_figure(decoded, {"G": ["TempA", "DoesNotExist"]})
    assert skipped == ["DoesNotExist"]
    assert len(fig.data) == 1


def test_empty_groups_returns_figure() -> None:
    fig, skipped = build_grouped_figure(_decoded(), {})
    assert fig is not None
    assert skipped == []


def test_plot_grouped_writes_html(tmp_path: Path) -> None:
    out = plot_grouped(_decoded(), {"All": ["TempA", "Volt"]}, tmp_path / "g.html")
    assert out.exists()
    text = out.read_text(encoding="utf-8")
    assert "TempA" in text and "Plotly" in text
