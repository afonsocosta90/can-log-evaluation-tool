"""Tests for the headless analysis pipeline (shared by UI and CLI)."""

from __future__ import annotations

from pathlib import Path

import plotly.graph_objects as go

from can_eval.config import AnalysisConfig
from can_eval.evaluate import EvaluationResult
from can_eval.pipeline import run_analysis
from tests.conftest import DBC_PATH

_EXAMPLE_SPEC = Path(__file__).resolve().parents[1] / "examples" / "spec.example.yaml"


def _config(log_path: Path, expected: dict[str, float], **kw: object) -> AnalysisConfig:
    names = list(expected)[:4]
    return AnalysisConfig(
        dbc_path=DBC_PATH,
        log_path=log_path,
        groups={"All": names},
        **kw,  # type: ignore[arg-type]
    )


def test_run_analysis_produces_figure(
    synthetic_blf: tuple[Path, dict[str, float]],
) -> None:
    path, expected = synthetic_blf
    result = run_analysis(_config(path, expected))

    assert isinstance(result.figure, go.Figure)
    assert result.stats.frames_decoded == result.stats.frames_total
    assert len(result.decoded) > 0
    assert result.eval_result is None  # run_tests defaults to False


def test_run_analysis_runs_evaluation(
    synthetic_blf: tuple[Path, dict[str, float]],
) -> None:
    path, expected = synthetic_blf
    cfg = _config(path, expected, run_tests=True, spec_path=_EXAMPLE_SPEC)
    result = run_analysis(cfg, run_evaluation=True)
    # Evaluation now runs and yields an aggregate result (the example spec references signals
    # that are absent from the synthetic log, so those checks fail rather than raise).
    assert isinstance(result.eval_result, EvaluationResult)
    assert result.eval_result.checks


def test_run_analysis_skips_evaluation_when_requested(
    synthetic_blf: tuple[Path, dict[str, float]],
) -> None:
    path, expected = synthetic_blf
    cfg = _config(path, expected, run_tests=True, spec_path=_EXAMPLE_SPEC)
    # run_evaluation=False must not evaluate at all.
    result = run_analysis(cfg, run_evaluation=False)
    assert isinstance(result.figure, go.Figure)
    assert result.eval_result is None
