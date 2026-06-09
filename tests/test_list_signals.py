"""Tests for the DBC signal catalogue used by the UI and ``--list-signals``."""

from __future__ import annotations

from pathlib import Path

from cantools.database import Database

from can_eval.decode import decode_log, list_signals
from can_eval.reader import read_can_log


def test_list_signals_basic(db: Database) -> None:
    infos = list_signals(db)
    assert infos, "expected a non-empty signal catalogue"
    # Sorted by name, and every entry is fully populated.
    assert infos == sorted(infos, key=lambda s: s.name)
    assert all(info.name and info.message for info in infos)
    # Frame identifier is present and rendered as "<message> (0x...)".
    assert all(isinstance(info.frame_id, int) and info.frame_id >= 0 for info in infos)
    assert all(info.frame_label.endswith(")") and "0x" in info.frame_label for info in infos)


def test_list_signals_match_decoded_keys(
    synthetic_blf: tuple[Path, dict[str, float]], db: Database
) -> None:
    """Catalogue names must line up with the keys produced when a log is decoded."""
    path, _expected = synthetic_blf
    decoded, _stats = decode_log(read_can_log(path), db)

    catalogue = {info.name for info in list_signals(db)}
    for decoded_name in decoded:
        assert decoded_name in catalogue, f"{decoded_name!r} missing from list_signals()"
