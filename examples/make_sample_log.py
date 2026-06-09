"""Generate a small synthetic .blf log from the project DBC for manual smoke-testing.

Usage:  poetry run python examples/make_sample_log.py [out.blf]

Writes a few flat messages with time-varying thermal-ish signals so the read -> decode ->
plot pipeline has something realistic to chew on without a recorded log.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import can
import cantools

DBC = Path(__file__).resolve().parents[1] / "dbc" / "DBC_SW03.03.00_PWT_CAN_2.dbc"


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("sample.blf")
    db = cantools.database.load_file(str(DBC))
    messages = [m for m in db.messages if not m.is_multiplexed() and m.signals][:4]

    writer = can.BLFWriter(str(out))
    n = 200
    for i in range(n):
        t = 1000.0 + i * 0.1
        for m in messages:
            values = {}
            for s in m.signals:
                lo = s.minimum if s.minimum is not None else 0.0
                hi = s.maximum if s.maximum is not None else (lo + 1.0)
                # A gentle sine sweep that stays safely inside the signal's valid range
                # (amplitude < 0.5 so rounding never pushes past the raw min/max).
                frac = 0.5 + 0.45 * math.sin(2 * math.pi * (i / n) + hash(s.name) % 7)
                values[s.name] = lo + frac * (hi - lo)
            try:
                data = m.encode(values, strict=False)
            except OverflowError:
                # Some DBC signals declare a min/max that doesn't fit their raw bit field
                # cleanly; fall back to encodable minimums for this message.
                safe = {s.name: (s.minimum if s.minimum is not None else 0.0) for s in m.signals}
                data = m.encode(safe, strict=False)
            writer(
                can.Message(
                    arbitration_id=m.frame_id,
                    is_extended_id=m.is_extended_frame,
                    data=data,
                    timestamp=t,
                )
            )
    writer.stop()
    print(f"Wrote {n * len(messages)} frames across {len(messages)} messages to {out}")


if __name__ == "__main__":
    main()
