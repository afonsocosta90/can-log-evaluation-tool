"""Read a CAN log file into a stream of raw CAN frames.

Supports ``.blf``, ``.asc`` and ``.mf4`` via python-can's reader machinery. ``.mf4``
additionally requires the ``asammdf`` package (a dependency of this project).
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import can

SUPPORTED_SUFFIXES = (".blf", ".asc", ".mf4")


def read_can_log(path: str | Path) -> Iterator[can.Message]:
    """Yield raw :class:`can.Message` frames from a CAN log file.

    The file format is selected from the path suffix. This is a generator, so a large log
    is streamed frame-by-frame rather than loaded entirely into memory.

    Args:
        path: Path to a ``.blf``, ``.asc`` or ``.mf4`` log file.

    Yields:
        Each :class:`can.Message` in the log, in file order. The fields used downstream are
        ``timestamp`` (float seconds), ``arbitration_id`` and ``data``.

    Raises:
        FileNotFoundError: If ``path`` does not exist.
        ValueError: If the suffix is not one of :data:`SUPPORTED_SUFFIXES`.
        RuntimeError: If reading ``.mf4`` but ``asammdf`` is not installed.
    """
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"CAN log not found: {path}")

    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise ValueError(
            f"Unsupported log format {suffix!r}; expected one of {SUPPORTED_SUFFIXES}."
        )

    try:
        # can.LogReader dispatches on the suffix to BLFReader / ASCReader / MF4Reader.
        with can.LogReader(path) as reader:
            yield from reader
    except ImportError as exc:  # asammdf missing for .mf4
        raise RuntimeError(
            f"Reading {suffix} logs requires the 'asammdf' package: {exc}"
        ) from exc
