"""Test-spec model and loader.

STUB MODULE — this is part of the evaluation logic you are implementing yourself.

The dataclasses below define the *shape* of a test spec (a typed contract you can build
against); feel free to reshape them as your evaluation design firms up. The behaviour
(:func:`load_spec`) is left as a ``NotImplementedError`` for you to fill in.

A test spec is authored in YAML (see ``examples/spec.example.yaml``). It names the signals
to watch and, per signal, a list of pass/fail checks.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal, Union


@dataclass
class ThresholdCheck:
    """A signal must stay on one side of an absolute limit.

    Example: "battery coolant temperature must never exceed 60 degC".

    Attributes:
        bound: The limit value.
        direction: ``"max"`` => values must be ``<= bound``; ``"min"`` => ``>= bound``.
        inclusive: Whether reaching ``bound`` exactly counts as passing.
    """

    bound: float
    direction: Literal["max", "min"]
    inclusive: bool = True


@dataclass
class RangeCheck:
    """A signal must remain within ``[low, high]`` for the whole run."""

    low: float
    high: float
    inclusive: bool = True


@dataclass
class RateOfChangeCheck:
    """The signal's rate of change (per second) must not exceed a limit.

    Attributes:
        max_per_second: Maximum allowed magnitude of d(value)/d(time), in signal-units/s.
    """

    max_per_second: float


@dataclass
class TimeInStateCheck:
    """A time-based condition on how long / how soon the signal is in some state.

    Examples: "stay below 80 degC for the whole run", "reach 45 degC within 120 s".

    Attributes:
        predicate: Comparison operator applied to the signal vs. ``value``.
        value: The threshold the predicate compares against.
        within_seconds: If set, the predicate must become true at least once before this
            time (seconds from start) — a "reach Z within N seconds" check.
        for_at_least_seconds: If set, the predicate must hold continuously for at least this
            long — a "stay in state for N seconds" check.
    """

    predicate: Literal["<", "<=", ">", ">=", "==", "!="]
    value: float
    within_seconds: float | None = None
    for_at_least_seconds: float | None = None


# Any single criterion that can be attached to a signal.
Check = Union[ThresholdCheck, RangeCheck, RateOfChangeCheck, TimeInStateCheck]


@dataclass
class SignalCriteria:
    """All pass/fail checks to apply to one named signal."""

    signal: str
    checks: list[Check] = field(default_factory=list)


@dataclass
class TestSpec:
    """A complete test spec: a name plus per-signal criteria."""

    name: str
    signals: list[SignalCriteria] = field(default_factory=list)


def load_spec(path: str | Path) -> TestSpec:
    """Parse a YAML test-spec file into a :class:`TestSpec`.

    STUB — implement this. Suggested approach: ``yaml.safe_load`` the file, then build the
    dataclasses above, dispatching each check entry to the right ``*Check`` type by a
    ``type:`` field (or by which keys are present).

    Args:
        path: Path to the YAML spec file.

    Returns:
        The parsed :class:`TestSpec`.

    Raises:
        NotImplementedError: Always, until implemented.
    """
    raise NotImplementedError(
        "TODO: parse the YAML test spec at `path` into a TestSpec (see "
        "examples/spec.example.yaml for the target format)."
    )
