"""Turning check results into something to read."""
from __future__ import annotations

import json
import os
import sys

from .checks import ORDER, PROBLEM, SKIP, WARN, OK, Result

ICON = {OK: "✔", WARN: "!", PROBLEM: "✖", SKIP: "-"}
COLOR = {OK: "\033[32m", WARN: "\033[33m", PROBLEM: "\033[31m", SKIP: "\033[90m"}
RESET = "\033[0m"


def _use_color(stream) -> bool:
    return hasattr(stream, "isatty") and stream.isatty() and not os.environ.get("NO_COLOR")


def text(results: list[Result], path: str = "", duration: float = 0.0, color: bool | None = None) -> str:
    if color is None:
        color = _use_color(sys.stdout)
    lines = []
    if path:
        lines.append(f"{path}  ({duration / 60:.1f} min)" if duration else path)
        lines.append("")
    for r in sorted(results, key=lambda r: ORDER.get(r.status, 9)):
        mark = f"{COLOR[r.status]}{ICON[r.status]}{RESET}" if color else ICON[r.status]
        lines.append(f"{mark} {r.name}: {r.summary}")
        for d in r.details:
            lines.append(f"    {d}")
        if r.cause:
            lines.append(f"    why: {r.cause}")
        if r.docs and r.status in (WARN, PROBLEM):
            lines.append(f"    more: {r.docs}")
    counts = {s: sum(1 for r in results if r.status == s) for s in (PROBLEM, WARN, OK, SKIP)}
    lines += ["", f"{counts[PROBLEM]} problem, {counts[WARN]} warning, {counts[OK]} ok, {counts[SKIP]} skipped"]
    return "\n".join(lines)


def as_json(results: list[Result], path: str = "", duration: float = 0.0) -> str:
    return json.dumps({"file": path, "duration_s": round(duration, 1),
                       "results": [r.to_dict() for r in results]}, indent=2)
