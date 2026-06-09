"""End-to-end tests for the read -> decode pipeline using a synthetic log."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from cantools.database import Database

from can_eval.decode import decode_log
from can_eval.reader import read_can_log
from tests.conftest import N_FRAMES_PER_MESSAGE


def _check_decoded(path: Path, expected: dict[str, float], db: Database) -> None:
    decoded, stats = decode_log(read_can_log(path), db)

    assert stats.frames_decoded == stats.frames_total
    assert stats.frames_unknown_id == 0
    assert stats.frames_failed == 0

    for name, value in expected.items():
        assert name in decoded, f"missing decoded signal {name!r}"
        series = decoded[name]
        # One sample per frame of the source message.
        assert series.times.shape == series.values.shape
        assert series.times.shape[0] == N_FRAMES_PER_MESSAGE
        # Times are relative to the first frame in the log -> non-negative, non-decreasing.
        assert series.times[0] >= 0.0
        assert np.all(np.diff(series.times) >= 0)
        # Encoded value round-trips through decode.
        assert series.values[0] == pytest.approx(value, abs=1e-6)

    # The earliest sample across all signals is at t = 0 (relative time origin).
    assert min(s.times[0] for s in decoded.values()) == pytest.approx(0.0, abs=1e-6)


def test_decode_asc(synthetic_asc: tuple[Path, dict[str, float]], db: Database) -> None:
    path, expected = synthetic_asc
    _check_decoded(path, expected, db)


def test_decode_blf(synthetic_blf: tuple[Path, dict[str, float]], db: Database) -> None:
    path, expected = synthetic_blf
    _check_decoded(path, expected, db)


def test_unsupported_suffix(tmp_path: Path) -> None:
    bad = tmp_path / "log.txt"
    bad.write_text("not a can log")
    with pytest.raises(ValueError, match="Unsupported log format"):
        list(read_can_log(bad))


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        list(read_can_log(tmp_path / "nope.blf"))
