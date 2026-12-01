"""Vibration and accelerometer clipping (ArduPilot VIBE messages).

Thresholds follow the ArduPilot docs: vibration under ~30 m/s/s is normally fine, above 30 may cause
problems and above 60 nearly always causes position or altitude hold problems. Any clipping means
the accelerometer hit its range limit.
https://ardupilot.org/copter/docs/common-measuring-vibration.html
"""
from __future__ import annotations

from . import OK, PROBLEM, SKIP, WARN, Result

NAME = "Vibration"
NEEDS = {"VIBE"}
DOCS = "https://ardupilot.org/copter/docs/common-measuring-vibration.html"
WARN_LEVEL = 30.0
PROBLEM_LEVEL = 60.0
CAUSE = ("Usually mechanical: unbalanced or chipped props, a flight controller that isn't soft-mounted, "
         "a loose arm or motor screw, or a cable pulling on the flight controller. Fix these before tuning.")


def percentile(values: list[float], p: float) -> float:
    """p-th percentile (0-100) with linear interpolation; values need not be sorted."""
    if not values:
        return 0.0
    s = sorted(values)
    k = (len(s) - 1) * p / 100
    lo = int(k)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def _clip_increase(rows: list[dict]) -> int:
    """Clip counters are cumulative: the increase over the log is the number of clipping events.
    Newer logs have one `Clip` per IMU, older ones `Clip0/1/2` in a single row."""
    total = 0
    for key in ("Clip", "Clip0", "Clip1", "Clip2"):
        vals = [r[key] for r in rows if key in r]
        if vals:
            total += max(0, int(max(vals)) - int(min(vals)))
    return total


def check(log) -> Result:
    rows = log.get("VIBE")
    if not rows:
        return Result(NAME, SKIP, "no VIBE messages in this log (is IMU logging on in LOG_BITMASK?)", docs=DOCS)

    by_imu: dict[int, list[dict]] = {}
    for r in rows:
        by_imu.setdefault(int(r.get("IMU", 0)), []).append(r)

    worst_level, worst_line, clips, details = 0.0, "", 0, []
    for imu, imu_rows in sorted(by_imu.items()):
        parts = []
        for axis in ("VibeX", "VibeY", "VibeZ"):
            vals = [float(r[axis]) for r in imu_rows if axis in r]
            if not vals:
                continue
            # 95th percentile, not max: a hard landing spikes for a moment and that's not a vibration problem
            p95, peak = percentile(vals, 95), max(vals)
            parts.append(f"{axis[-1]} {p95:.1f} (max {peak:.1f})")
            if p95 > worst_level:
                worst_level = p95
                worst_line = f"{axis[-1]} axis" + (f" of IMU{imu}" if len(by_imu) > 1 else "")
        imu_clips = _clip_increase(imu_rows)
        clips += imu_clips
        label = f"IMU{imu}" if len(by_imu) > 1 else "IMU"
        details.append(f"{label}: " + ", ".join(parts) + f" m/s/s (95th pct), clipping events: {imu_clips}")

    if worst_level >= PROBLEM_LEVEL:
        status, summary = PROBLEM, f"vibration is high ({worst_level:.0f} m/s/s on {worst_line})"
    elif worst_level >= WARN_LEVEL:
        status, summary = WARN, f"vibration is a bit high ({worst_level:.0f} m/s/s on {worst_line})"
    else:
        status, summary = OK, f"vibration looks fine (worst {worst_level:.0f} m/s/s, under {WARN_LEVEL:.0f})"
    if clips:
        if status == OK:
            status = WARN
            summary = f"vibration level is fine but the accelerometer clipped {clips} times"
        else:
            summary += f", and the accelerometer clipped {clips} times"
    return Result(NAME, status, summary, details, CAUSE if status != OK else None, DOCS)
