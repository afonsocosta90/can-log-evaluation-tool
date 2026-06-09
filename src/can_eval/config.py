"""Analysis configuration: what the UI assembles and the pipeline consumes.

An :class:`AnalysisConfig` is the bridge between the configuration UI and the headless
analysis pipeline. It can be saved to / loaded from YAML so a configuration set up in the UI
can be re-run from the command line (``can-eval --config ...``).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class AnalysisConfig:
    """A complete, runnable analysis configuration.

    Attributes:
        dbc_path: Path to the DBC database file.
        log_path: Path to the CAN log (.blf/.asc/.mf4).
        groups: Ordered mapping of *graph group name* -> list of signal names to plot in that
            group. Signal names must match decoded keys (see
            :func:`can_eval.decode.list_signals`). Within a group, signals are split into one
            stacked sub-chart per distinct unit.
        run_tests: Whether to run the (user-implemented) pass/fail evaluation.
        spec_path: Path to the YAML test spec; required when ``run_tests`` is true.
    """

    dbc_path: Path
    log_path: Path
    groups: dict[str, list[str]] = field(default_factory=dict)
    run_tests: bool = False
    spec_path: Path | None = None


def save_config(config: AnalysisConfig, path: str | Path) -> Path:
    """Serialize an :class:`AnalysisConfig` to a YAML file.

    Args:
        config: The configuration to save.
        path: Destination ``.yaml`` path.

    Returns:
        The path written to.
    """
    path = Path(path)
    data = {
        "dbc_path": str(config.dbc_path),
        "log_path": str(config.log_path),
        "groups": {name: list(signals) for name, signals in config.groups.items()},
        "run_tests": config.run_tests,
        "spec_path": str(config.spec_path) if config.spec_path is not None else None,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        yaml.safe_dump(data, fh, sort_keys=False)
    return path


def load_config(path: str | Path) -> AnalysisConfig:
    """Load an :class:`AnalysisConfig` from a YAML file written by :func:`save_config`."""
    with Path(path).open(encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}

    spec = data.get("spec_path")
    return AnalysisConfig(
        dbc_path=Path(data["dbc_path"]),
        log_path=Path(data["log_path"]),
        groups={name: list(signals) for name, signals in (data.get("groups") or {}).items()},
        run_tests=bool(data.get("run_tests", False)),
        spec_path=Path(spec) if spec else None,
    )
