"""Headless analysis pipeline shared by the UI and the CLI.

:func:`run_analysis` is the single entry point that turns an :class:`AnalysisConfig` into a
decoded log, a grouped Plotly figure, and (optionally) an evaluation result. Both the
Streamlit app and ``can-eval --config`` call it so they stay behaviourally identical.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import cast

import cantools
import plotly.graph_objects as go
from cantools.database import Database

from can_eval.config import AnalysisConfig
from can_eval.decode import DecodeStats, decode_log
from can_eval.models import DecodedLog
from can_eval.plotting import build_grouped_figure
from can_eval.reader import read_can_log


@dataclass
class AnalysisResult:
    """Everything :func:`run_analysis` produces from one configuration."""

    decoded: DecodedLog
    stats: DecodeStats
    figure: go.Figure
    skipped_signals: list[str] = field(default_factory=list)
    # Populated only when evaluation runs and succeeds; the evaluation modules are user stubs,
    # so this stays None unless they have been implemented.
    eval_result: object | None = None


def run_analysis(config: AnalysisConfig, run_evaluation: bool = True) -> AnalysisResult:
    """Decode the log, build the grouped figure, and optionally evaluate against the spec.

    Args:
        config: The analysis configuration (DBC, log, groups, test toggle, spec).
        run_evaluation: If false, the test spec is never touched even when
            ``config.run_tests`` is set (lets a caller plot first and evaluate separately).

    Returns:
        An :class:`AnalysisResult`.

    Raises:
        NotImplementedError: If evaluation is requested but the user's ``spec``/``evaluate``
            stubs are not yet implemented. Callers (UI/CLI) are expected to catch this and
            surface it as a friendly message — the decode + figure are still built first.
    """
    db = cast(Database, cantools.database.load_file(str(config.dbc_path)))
    decoded, stats = decode_log(read_can_log(config.log_path), db)
    figure, skipped = build_grouped_figure(decoded, config.groups, title=config.log_path.name)

    result = AnalysisResult(
        decoded=decoded, stats=stats, figure=figure, skipped_signals=skipped
    )

    if run_evaluation and config.run_tests and config.spec_path is not None:
        # Imported lazily: these are the user-implemented stub modules.
        from can_eval.evaluate import evaluate
        from can_eval.spec import load_spec

        spec = load_spec(config.spec_path)
        result.eval_result = evaluate(decoded, spec)

    return result
