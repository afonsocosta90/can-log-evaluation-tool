"""Shared test fixtures.

These build a *synthetic* CAN log from the real project DBC so the read/decode pipeline
can be tested end-to-end without needing a recorded log file.
"""

from __future__ import annotations

from pathlib import Path

import can
import cantools
import pytest
from cantools.database import Database

DBC_PATH = Path(__file__).resolve().parents[1] / "dbc" / "DBC_SW03.03.00_PWT_CAN_2.dbc"

N_FRAMES_PER_MESSAGE = 5
T0 = 1000.0  # non-zero start, to exercise relative-time conversion


@pytest.fixture(scope="session")
def db() -> Database:
    return cantools.database.load_file(str(DBC_PATH))


def _encodable_values(message: cantools.database.Message) -> dict[str, float]:
    """A signal->value dict that encodes cleanly for a (non-multiplexed) message."""
    values: dict[str, float] = {}
    for sig in message.signals:
        if sig.minimum is not None and sig.minimum > 0:
            values[sig.name] = sig.minimum
        elif sig.maximum is not None and sig.maximum < 0:
            values[sig.name] = sig.maximum
        else:
            values[sig.name] = 0
    return values


def _pick_messages(db: Database, count: int = 3) -> list[cantools.database.Message]:
    """First few flat (non-multiplexed) messages with at least one signal."""
    picked = [m for m in db.messages if not m.is_multiplexed() and m.signals]
    return picked[:count]


def _expected(messages: list[cantools.database.Message]) -> dict[str, float]:
    """Map decoded signal name -> expected value for the synthetic frames.

    Mirrors the decoder's collision rule: names appearing in >1 picked message are
    qualified as "<Message>.<Signal>".
    """
    from collections import Counter

    name_counts: Counter[str] = Counter()
    for m in messages:
        for name in {s.name for s in m.signals}:
            name_counts[name] += 1

    expected: dict[str, float] = {}
    for m in messages:
        vals = _encodable_values(m)
        for name, val in vals.items():
            key = f"{m.name}.{name}" if name_counts[name] > 1 else name
            expected[key] = float(val)
    return expected


def _write_log(path: Path, db: Database) -> dict[str, float]:
    """Write a synthetic log and return the expected decoded {signal: value}."""
    messages = _pick_messages(db)
    log_writer: can.Listener
    if path.suffix == ".asc":
        log_writer = can.ASCWriter(str(path))
    elif path.suffix == ".blf":
        log_writer = can.BLFWriter(str(path))
    else:  # pragma: no cover - guarded by callers
        raise ValueError(path.suffix)

    t = T0
    for i in range(N_FRAMES_PER_MESSAGE):
        for m in messages:
            data = m.encode(_encodable_values(m), strict=False)
            frame = can.Message(
                arbitration_id=m.frame_id,
                is_extended_id=m.is_extended_frame,
                data=data,
                timestamp=t,
            )
            log_writer(frame)
            t += 0.01
    log_writer.stop()
    return _expected(messages)


@pytest.fixture
def synthetic_asc(tmp_path: Path, db: Database) -> tuple[Path, dict[str, float]]:
    path = tmp_path / "synthetic.asc"
    expected = _write_log(path, db)
    return path, expected


@pytest.fixture
def synthetic_blf(tmp_path: Path, db: Database) -> tuple[Path, dict[str, float]]:
    path = tmp_path / "synthetic.blf"
    expected = _write_log(path, db)
    return path, expected
