"""Round-trip tests for AnalysisConfig YAML save/load."""

from __future__ import annotations

from pathlib import Path

from can_eval.config import AnalysisConfig, load_config, save_config


def test_config_roundtrip_with_spec(tmp_path: Path) -> None:
    cfg = AnalysisConfig(
        dbc_path=Path("dbc/some.dbc"),
        log_path=Path("logs/run.blf"),
        groups={"Temps": ["DC1_Temp", "BattTemp"], "Power": ["BMS_Voltage"]},
        run_tests=True,
        spec_path=Path("examples/spec.example.yaml"),
    )
    out = save_config(cfg, tmp_path / "cfg.yaml")
    loaded = load_config(out)

    assert loaded == cfg


def test_config_roundtrip_without_spec(tmp_path: Path) -> None:
    cfg = AnalysisConfig(
        dbc_path=Path("a.dbc"),
        log_path=Path("b.asc"),
        groups={"g": ["x"]},
        run_tests=False,
        spec_path=None,
    )
    loaded = load_config(save_config(cfg, tmp_path / "cfg.yaml"))
    assert loaded == cfg
    assert loaded.spec_path is None
