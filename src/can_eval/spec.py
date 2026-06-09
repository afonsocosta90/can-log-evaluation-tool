"""Test-spec model and loader.

A test spec is authored in YAML (see ``examples/spec.example.yaml``). It names the signals
to watch and, per signal, a list of pass/fail checks. Each check carries a ``type``
discriminator (``threshold`` / ``range`` / ``rate_of_change`` / ``time_in_state``) that
selects which dataclass it is parsed into.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, Union

import yaml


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

    __test__ = False  # tells pytest this 'Test*' class is not a test case

    name: str
    signals: list[SignalCriteria] = field(default_factory=list)


class SpecError(ValueError):
    """Raised when a test-spec file is malformed."""


def load_spec(path: str | Path) -> TestSpec:
    """Parse a YAML test-spec file into a :class:`TestSpec`.

    Args:
        path: Path to the YAML spec file (see ``examples/spec.example.yaml``).

    Returns:
        The parsed :class:`TestSpec`.

    Raises:
        SpecError: If the file is not a mapping, a signal entry is missing its ``signal``
            key, or a check has an unknown/incomplete ``type``.
    """
    with Path(path).open(encoding="utf-8") as fh:
        data = yaml.safe_load(fh)

    if not isinstance(data, dict):
        raise SpecError(f"Spec file must be a YAML mapping, got {type(data).__name__}.")

    name = str(data.get("name", "unnamed"))
    signals: list[SignalCriteria] = []
    for entry in data.get("signals", []) or []:
        if "signal" not in entry:
            raise SpecError(f"Each signal entry needs a 'signal' key: {entry!r}")
        checks = [_parse_check(c) for c in (entry.get("checks") or [])]
        signals.append(SignalCriteria(signal=str(entry["signal"]), checks=checks))

    return TestSpec(name=name, signals=signals)


def _parse_check(raw: dict[str, Any]) -> Check:
    """Build the right ``*Check`` dataclass from a raw YAML check entry by its ``type``."""
    try:
        kind = raw["type"]
    except (KeyError, TypeError) as exc:
        raise SpecError(f"Check is missing a 'type': {raw!r}") from exc

    try:
        if kind == "threshold":
            return ThresholdCheck(
                bound=float(raw["bound"]),
                direction=raw["direction"],
                inclusive=bool(raw.get("inclusive", True)),
            )
        if kind == "range":
            return RangeCheck(
                low=float(raw["low"]),
                high=float(raw["high"]),
                inclusive=bool(raw.get("inclusive", True)),
            )
        if kind == "rate_of_change":
            return RateOfChangeCheck(max_per_second=float(raw["max_per_second"]))
        if kind == "time_in_state":
            within = raw.get("within_seconds")
            hold = raw.get("for_at_least_seconds")
            return TimeInStateCheck(
                predicate=raw["predicate"],
                value=float(raw["value"]),
                within_seconds=None if within is None else float(within),
                for_at_least_seconds=None if hold is None else float(hold),
            )
    except (KeyError, TypeError, ValueError) as exc:
        raise SpecError(f"Malformed {kind!r} check {raw!r}: {exc}") from exc

    raise SpecError(
        f"Unknown check type {kind!r}; expected one of "
        "threshold / range / rate_of_change / time_in_state."
    )
