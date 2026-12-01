"""Tiny ArduPilot DataFlash (.bin) writer for tests.

Real logs are big and contain a home location, so tests build small synthetic ones instead.
Every message is 0xA3 0x95 <type id> <payload>; FMT messages (type 128) describe the others.

    w = DataFlashWriter()
    w.define(200, "VIBE", "QBfffI", "TimeUS,IMU,VibeX,VibeY,VibeZ,Clip")
    w.write("VIBE", 1_000_000, 0, 5.0, 6.0, 9.0, 0)
    w.save(tmp_path / "flight.bin")
"""
from __future__ import annotations

import struct
from pathlib import Path

HEAD = b"\xa3\x95"
# DataFlash format characters -> struct codes (the subset tests need)
CODES = {"b": "b", "B": "B", "h": "h", "H": "H", "i": "i", "I": "I", "f": "f", "d": "d",
         "q": "q", "Q": "Q", "n": "4s", "N": "16s", "Z": "64s"}


class DataFlashWriter:
    def __init__(self):
        self.data = bytearray()
        self.types: dict[str, tuple[int, str]] = {}
        self._fmt(128, "FMT", "BBnNZ", "Type,Length,Name,Format,Columns")

    @staticmethod
    def _struct(fmt: str) -> str:
        return "<" + "".join(CODES[c] for c in fmt)

    def _fmt(self, type_id: int, name: str, fmt: str, columns: str) -> None:
        length = 3 + struct.calcsize(self._struct(fmt))
        payload = struct.pack(self._struct("BBnNZ"), type_id, length, name.encode(), fmt.encode(), columns.encode())
        self.data += HEAD + bytes([128]) + payload
        self.types[name] = (type_id, fmt)

    def define(self, type_id: int, name: str, fmt: str, columns: str) -> None:
        self._fmt(type_id, name, fmt, columns)

    def write(self, name: str, *values) -> None:
        type_id, fmt = self.types[name]
        vals = [v.encode() if isinstance(v, str) else v for v in values]
        self.data += HEAD + bytes([type_id]) + struct.pack(self._struct(fmt), *vals)

    def save(self, path: str | Path) -> Path:
        Path(path).write_bytes(bytes(self.data))
        return Path(path)


def vibe_log(path, levels, clips=(0,), imu_count=1, legacy=False, step_us=100_000):
    """A log with VIBE rows. `levels` is a list of (x, y, z); clip counters rise through `clips`."""
    w = DataFlashWriter()
    if legacy:
        w.define(200, "VIBE", "QfffIII", "TimeUS,VibeX,VibeY,VibeZ,Clip0,Clip1,Clip2")
    else:
        w.define(200, "VIBE", "QBfffI", "TimeUS,IMU,VibeX,VibeY,VibeZ,Clip")
    for i, (x, y, z) in enumerate(levels):
        clip = clips[min(i * len(clips) // max(len(levels), 1), len(clips) - 1)]
        t = 1_000_000 + i * step_us
        for imu in range(imu_count):
            if legacy:
                w.write("VIBE", t, x, y, z, clip, 0, 0)
            else:
                w.write("VIBE", t, imu, x, y, z, clip)
    return w.save(path)
