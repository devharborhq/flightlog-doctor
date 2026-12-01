"""Reading flight logs into plain Python tables.

Checks never touch pymavlink directly: they get a `Log`, which is just "message type -> list of rows"
(each row a dict with a `t` field in seconds since boot). That keeps checks easy to write and easy to
test with hand-made data, and lets a PX4 reader fill the same structure later.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Log:
    path: str = ""
    messages: dict[str, list[dict]] = field(default_factory=dict)

    def get(self, msg_type: str) -> list[dict]:
        """All rows of one message type, oldest first (empty list if the log has none)."""
        return self.messages.get(msg_type, [])

    def has(self, msg_type: str) -> bool:
        return bool(self.messages.get(msg_type))

    @property
    def duration(self) -> float:
        """Seconds between the first and the last timestamped row in the log."""
        times = [r["t"] for rows in self.messages.values() for r in (rows[0], rows[-1]) if "t" in r]
        return max(times) - min(times) if times else 0.0

    @classmethod
    def from_rows(cls, messages: dict[str, list[dict]], path: str = "") -> "Log":
        """Build a log from hand-made rows (used by the tests). Rows with TimeUS get a `t` field."""
        out = {}
        for name, rows in messages.items():
            out[name] = [dict(r, t=r["TimeUS"] / 1e6) if "TimeUS" in r and "t" not in r else dict(r) for r in rows]
        return cls(path=path, messages=out)


def read_bin(path: str | Path, types: set[str] | None = None) -> Log:
    """Read an ArduPilot DataFlash .bin log. `types` limits which message types are kept
    (reading only what the checks need is much faster on long logs)."""
    from pymavlink import DFReader  # imported here so the checks and tests don't need it

    reader = DFReader.DFReader_binary(str(path), zero_time_base=True)
    messages: dict[str, list[dict]] = {}
    wanted = list(types) if types else None
    while True:
        m = reader.recv_match(type=wanted)
        if m is None:
            break
        name = m.get_type()
        if name in ("FMT", "FMTU", "UNIT", "MULT"):
            continue
        row = m.to_dict()
        row.pop("mavpackettype", None)
        if "TimeUS" in row:
            row["t"] = row["TimeUS"] / 1e6
        messages.setdefault(name, []).append(row)
    return Log(path=str(path), messages=messages)


def read(path: str | Path, types: set[str] | None = None) -> Log:
    """Pick a reader from the file extension."""
    suffix = Path(path).suffix.lower()
    if suffix in (".bin", ".log"):
        return read_bin(path, types)
    if suffix == ".ulg":
        raise NotImplementedError("PX4 .ulg logs aren't supported yet (see the open issue)")
    raise ValueError(f"don't know how to read {suffix or 'this file'}; expected an ArduPilot .bin")
