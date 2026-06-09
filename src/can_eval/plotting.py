"""Render decoded signals as an interactive Plotly HTML plot."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from can_eval.models import DecodedLog


def plot_signals(
    decoded: DecodedLog,
    out_html: str | Path,
    title: str = "CAN log signals",
) -> Path:
    """Write an interactive HTML plot of all decoded signals over time.

    Every signal is drawn as a toggleable trace on a single shared time axis (the legend
    lets you isolate individual signals by clicking). Because all signals share one y-axis,
    signals with very different units/scales (e.g. volts vs. degrees C) will appear at
    different vertical magnitudes — use the legend to focus on a comparable subset.

    Args:
        decoded: Map of signal name -> :class:`~can_eval.models.SignalSeries`.
        out_html: Destination path for the standalone ``.html`` file.
        title: Plot title.

    Returns:
        The path the HTML file was written to.
    """
    out_html = Path(out_html)
    fig = go.Figure()

    for name in sorted(decoded):
        series = decoded[name]
        label = f"{name} [{series.unit}]" if series.unit else name
        fig.add_trace(
            go.Scattergl(  # WebGL backend stays responsive with many points/traces
                x=series.times,
                y=series.values,
                mode="lines",
                name=label,
                hovertemplate=(
                    f"<b>{name}</b><br>t=%{{x:.3f}} s<br>"
                    f"value=%{{y}} {series.unit}<extra></extra>"
                ),
            )
        )

    fig.update_layout(
        title=title,
        xaxis_title="time [s]",
        yaxis_title="signal value",
        hovermode="x unified",
        legend_title="signals",
        template="plotly_white",
    )

    out_html.parent.mkdir(parents=True, exist_ok=True)
    fig.write_html(out_html, include_plotlyjs="cdn")
    return out_html


def build_grouped_figure(
    decoded: DecodedLog,
    groups: Mapping[str, Sequence[str]],
    title: str = "CAN log signals",
) -> tuple[go.Figure, list[str]]:
    """Build a stacked figure: one group per section, one sub-chart per unit within a group.

    Layout is a vertical stack of sub-charts sharing the time x-axis. For each group (in the
    given order), its signals are split by unit and each distinct unit gets its own row, so a
    group that mixes (say) ``degC`` and ``V`` becomes two stacked sub-charts, each with its own
    y-scale. Signals requested in ``groups`` but absent from ``decoded`` are skipped.

    Args:
        decoded: Map of signal name -> :class:`~can_eval.models.SignalSeries`.
        groups: Ordered map of group name -> the signal names to plot in that group.
        title: Overall figure title.

    Returns:
        ``(figure, skipped)`` where ``skipped`` lists requested signal names not found in
        ``decoded``.
    """
    skipped: list[str] = []
    # Plan the rows: each entry is (group_name, unit, [signal names in this row]).
    rows: list[tuple[str, str, list[str]]] = []
    for group_name, signal_names in groups.items():
        by_unit: dict[str, list[str]] = {}
        for name in signal_names:
            series = decoded.get(name)
            if series is None:
                skipped.append(name)
                continue
            by_unit.setdefault(series.unit, []).append(name)
        for unit in sorted(by_unit):
            rows.append((group_name, unit, by_unit[unit]))

    if not rows:
        fig = go.Figure()
        fig.update_layout(
            title=f"{title} (no signals to plot)", template="plotly_white"
        )
        return fig, skipped

    fig = make_subplots(
        rows=len(rows),
        cols=1,
        shared_xaxes=True,
        subplot_titles=[f"{group} · {unit or 'NoUnit'}" for group, unit, _ in rows],
        vertical_spacing=min(0.08, 1.0 / len(rows)),
    )

    for row_idx, (group_name, unit, names) in enumerate(rows, start=1):
        for name in names:
            series = decoded[name]
            fig.add_trace(
                go.Scattergl(
                    x=series.times,
                    y=series.values,
                    mode="lines",
                    name=name,
                    legendgroup=group_name,
                    legendgrouptitle_text=group_name,
                    hovertemplate=(
                        f"<b>{name}</b><br>t=%{{x:.3f}} s<br>"
                        f"value=%{{y}} {unit}<extra></extra>"
                    ),
                ),
                row=row_idx,
                col=1,
            )
        fig.update_yaxes(title_text=unit or "value", row=row_idx, col=1)

    fig.update_xaxes(title_text="time [s]", row=len(rows), col=1)
    fig.update_layout(
        title=title,
        hovermode="x unified",
        template="plotly_white",
        height=max(300, 260 * len(rows)),
    )
    return fig, skipped


def plot_grouped(
    decoded: DecodedLog,
    groups: Mapping[str, Sequence[str]],
    out_html: str | Path,
    title: str = "CAN log signals",
) -> Path:
    """Write the grouped, per-unit stacked figure (see :func:`build_grouped_figure`) to HTML."""
    out_html = Path(out_html)
    fig, _skipped = build_grouped_figure(decoded, groups, title=title)
    out_html.parent.mkdir(parents=True, exist_ok=True)
    fig.write_html(out_html, include_plotlyjs="cdn")
    return out_html
