"""Test that the plotting stage writes a usable HTML file."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from can_eval.models import SignalSeries
from can_eval.plotting import plot_signals


def test_plot_signals_writes_html(tmp_path: Path) -> None:
    t = np.linspace(0.0, 10.0, 50)
    decoded = {
        "DC1_Temp": SignalSeries("DC1_Temp", t, 20.0 + t, "degC", "DCDC_Status"),
        "BMS_Voltage": SignalSeries("BMS_Voltage", t, 400.0 - t, "V", "BMS_State"),
    }

    out = plot_signals(decoded, tmp_path / "plot.html", title="unit test")

    assert out.exists()
    text = out.read_text(encoding="utf-8")
    assert out.stat().st_size > 0
    assert "DC1_Temp" in text  # trace label rendered into the HTML
    assert "Plotly" in text


def test_plot_signals_empty(tmp_path: Path) -> None:
    out = plot_signals({}, tmp_path / "empty.html")
    assert out.exists()
