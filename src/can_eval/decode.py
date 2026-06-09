"""Decode raw CAN frames against a DBC into named signal time-series."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any, cast

import can
import numpy as np
from cantools.database import Database

from can_eval.models import DecodedLog, SignalSeries

# Extended (29-bit) frame flag. cantools keys extended messages by frame_id with this bit
# set, so an extended frame's arbitration id must be OR-ed with it before DBC lookup.
_CAN_EFF_FLAG = 0x80000000


@dataclass
class DecodeStats:
    """Summary counters produced while decoding a log."""

    frames_total: int = 0
    frames_decoded: int = 0
    frames_unknown_id: int = 0  # arbitration id not present in the DBC
    frames_failed: int = 0  # known id but decode raised (bad length / partial mux)


@dataclass(frozen=True)
class SignalInfo:
    """Static description of a signal in a DBC (no time-series data).

    ``name`` matches the key the same signal would receive in a :data:`DecodedLog`, i.e. it
    is qualified as ``"<Message>.<Signal>"`` when the bare name is ambiguous across messages.
    ``message`` / ``frame_id`` identify the CAN frame the signal lives in (handy for finding
    a signal); ``frame_label`` renders that as e.g. ``"BatUMps (0x133)"``.
    """

    name: str
    unit: str
    message: str
    frame_id: int

    @property
    def frame_label(self) -> str:
        """Human-readable frame identifier, e.g. ``'BatUMps (0x133)'``."""
        return f"{self.message} (0x{self.frame_id:x})"


def list_signals(db: Database) -> list[SignalInfo]:
    """Return every signal defined in the DBC, with units and source message.

    Names use the same collision-qualification rule as :func:`decode_log`, so the entries
    here line up exactly with the keys produced when a log is decoded. Useful for populating
    a signal picker (the UI) or a ``--list-signals`` listing. Sorted by name.

    Args:
        db: A loaded cantools :class:`~cantools.database.Database`.

    Returns:
        Signals as :class:`SignalInfo`, sorted by ``name``.
    """
    ambiguous = _ambiguous_signal_names(db)
    infos: list[SignalInfo] = []
    for message in db.messages:
        for signal in message.signals:
            name = f"{message.name}.{signal.name}" if signal.name in ambiguous else signal.name
            infos.append(
                SignalInfo(
                    name=name,
                    unit=signal.unit or "",
                    message=message.name,
                    frame_id=message.frame_id,
                )
            )
    return sorted(infos, key=lambda s: s.name)


def decode_log(
    messages: Iterable[can.Message], db: Database
) -> tuple[DecodedLog, DecodeStats]:
    """Decode a stream of CAN frames into per-signal time-series.

    Timestamps are made relative to the first frame seen, so the series start at ``t = 0``.

    Args:
        messages: Iterable of raw :class:`can.Message` frames (e.g. from
            :func:`can_eval.reader.read_can_log`).
        db: A loaded cantools :class:`~cantools.database.Database` (the DBC).

    Returns:
        A ``(decoded, stats)`` tuple where ``decoded`` maps each signal name to its
        :class:`~can_eval.models.SignalSeries`, and ``stats`` holds decode counters.

    Notes:
        If a signal name occurs in more than one DBC message, all of its occurrences are
        stored under the qualified key ``"<Message>.<Signal>"`` so distinct signals that
        happen to share a name are never merged into one series.
    """
    ambiguous = _ambiguous_signal_names(db)

    times: dict[str, list[float]] = {}
    values: dict[str, list[float]] = {}
    units: dict[str, str] = {}
    source_msg: dict[str, str] = {}

    stats = DecodeStats()
    t0: float | None = None

    for frame in messages:
        stats.frames_total += 1
        if t0 is None:
            t0 = frame.timestamp
        rel_t = float(frame.timestamp - t0)

        lookup_id = frame.arbitration_id | _CAN_EFF_FLAG if frame.is_extended_id else frame.arbitration_id
        try:
            message = db.get_message_by_frame_id(lookup_id)
        except KeyError:
            stats.frames_unknown_id += 1
            continue

        try:
            decoded = cast(
                "dict[str, Any]", message.decode(bytes(frame.data), decode_choices=False)
            )
        except Exception:  # noqa: BLE001 - skip any frame the DBC cannot decode
            stats.frames_failed += 1
            continue

        stats.frames_decoded += 1
        unit_by_signal = {s.name: (s.unit or "") for s in message.signals}

        for sig_name, raw_value in decoded.items():
            key = f"{message.name}.{sig_name}" if sig_name in ambiguous else sig_name
            if key not in times:
                times[key] = []
                values[key] = []
                units[key] = unit_by_signal.get(sig_name, "")
                source_msg[key] = message.name
            try:
                value = float(raw_value)
            except (TypeError, ValueError):
                # Non-numeric (e.g. a residual enum object); skip this sample.
                continue
            times[key].append(rel_t)
            values[key].append(value)

    decoded_log: DecodedLog = {
        key: SignalSeries(
            name=key,
            times=np.asarray(times[key], dtype=float),
            values=np.asarray(values[key], dtype=float),
            unit=units[key],
            message=source_msg[key],
        )
        for key in times
    }
    return decoded_log, stats


def _ambiguous_signal_names(db: Database) -> set[str]:
    """Return signal names that appear in more than one message in the DBC."""
    msg_count: Counter[str] = Counter()
    for message in db.messages:
        for name in {signal.name for signal in message.signals}:
            msg_count[name] += 1
    return {name for name, count in msg_count.items() if count > 1}
