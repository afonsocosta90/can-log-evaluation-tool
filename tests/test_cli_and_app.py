"""Smoke tests for the CLI helpers and that the Streamlit app imports cleanly."""

from __future__ import annotations

from pathlib import Path

import pytest

from can_eval.cli import main
from tests.conftest import DBC_PATH


def test_list_signals_cli(capsys: pytest.CaptureFixture[str]) -> None:
    rc = main(["--dbc", str(DBC_PATH), "--list-signals"])
    assert rc == 0
    out = capsys.readouterr().out
    assert out.strip(), "expected signal listing on stdout"
    # Each line is "name<TAB>unit<TAB>message".
    assert all("\t" in line for line in out.splitlines())


def test_list_signals_requires_dbc(capsys: pytest.CaptureFixture[str]) -> None:
    rc = main(["--list-signals"])
    assert rc == 2
    assert "requires --dbc" in capsys.readouterr().err


def test_config_cli_runs(
    synthetic_blf: tuple[Path, dict[str, float]], tmp_path: Path
) -> None:
    from can_eval.config import AnalysisConfig, save_config

    path, expected = synthetic_blf
    cfg = AnalysisConfig(
        dbc_path=DBC_PATH,
        log_path=path,
        groups={"All": list(expected)[:3]},
    )
    cfg_path = save_config(cfg, tmp_path / "cfg.yaml")
    out_html = tmp_path / "out.html"

    rc = main(["--config", str(cfg_path), "--plot", str(out_html)])
    assert rc == 0
    assert out_html.exists()


def test_app_imports_without_side_effects() -> None:
    # Importing the module must not execute the Streamlit UI (render() is guarded by
    # __name__ == "__main__"), so this import should be clean.
    import can_eval.app  # noqa: F401
