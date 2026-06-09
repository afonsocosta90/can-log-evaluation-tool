"""Shared data types passed between the pipeline stages."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class SignalSeries:
    """A single decoded signal as a time-series.

    Attributes:
        name: Key under which this series is stored in a :data:`DecodedLog`. Usually the
            raw DBC signal name; if the same signal name occurs in more than one message it
            is qualified as ``"<Message>.<Signal>"`` so distinct signals are never merged.
        times: 1-D float array of timestamps in **seconds, relative to the first frame** in
            the log. Same length as ``values``. Not necessarily uniformly spaced — each
            signal is sampled whenever its message appears on the bus.
        values: 1-D float array of decoded **physical** (scaled/offset) values. Enumerated
            signals are kept numeric (raw value), not converted to their choice strings.
        unit: Engineering unit from the DBC (e.g. ``"V"``, ``"degC"``), or ``""`` if none.
        message: Name of the DBC message this signal was decoded from.
    """

    name: str
    times: np.ndarray
    values: np.ndarray
    unit: str
    message: str


# Map of signal name -> its decoded time-series. This is the central data structure the
# evaluation logic consumes.
DecodedLog = dict[str, SignalSeries]
