# flightlog-doctor

A plain-language health report for drone flight logs. Give it an ArduPilot `.bin` and instead of
scrolling through graphs you get something like:

```
! Vibration: vibration is a bit high (48 m/s/s on Z axis), and the accelerometer clipped 4 times
    IMU: X 10.0 (max 10.0), Y 12.0 (max 12.0), Z 48.0 (max 48.0) m/s/s (95th pct), clipping events: 4
    why: Usually mechanical: unbalanced or chipped props, a flight controller that isn't soft-mounted,
         a loose arm or motor screw, or a cable pulling on the flight controller. Fix these before tuning.
    more: https://ardupilot.org/copter/docs/common-measuring-vibration.html
```

Every check says what it saw, how bad it is and what usually causes it. It runs offline: your log,
which contains your home location, never leaves your machine.

> **Early days.** Version 0.1 has one check (vibration) and the plumbing for more. The other checks
> are open issues and a good way to get involved, see [Contributing](#contributing).

## Install and run

```bash
pip install git+https://github.com/devharborhq/flightlog-doctor
flightlog-doctor check 00000042.BIN
flightlog-doctor check 00000042.BIN --json   # for scripts
```

The exit code is `1` if any check found a problem, so it also works in scripts.

Where to find the log: on the flight controller's SD card under `APM/LOGS`, or download it with
Mission Planner / QGroundControl over USB.

## Checks

| Check | Status | Reads |
|---|---|---|
| Vibration and accelerometer clipping | ✅ done | `VIBE` |
| Battery: lowest voltage, sag under load, failsafe | open issue | `BAT`, `ERR` |
| GPS: satellites, HDop, fix losses, glitches | open issue | `GPS`, `ERR` |
| Event timeline: modes, arming, failsafes, errors | open issue | `MODE`, `EV`, `ERR`, `MSG` |
| Motor imbalance in hover | open issue | `RCOU` |
| EKF errors and failsafe | open issue | `ERR`, `MSG`, `XKF4` |
| PX4 `.ulg` support | open issue | |

Thresholds come from the ArduPilot documentation and every check links the page it is based on.
The report says "usually caused by", not "caused by": a log shows symptoms, not always the reason.

## How it works

```
flightlog/
  log.py           read the .bin with pymavlink into plain tables: message type -> list of rows
  checks/          one module per check: NAME, NEEDS (message types) and check(log) -> Result
  report.py        results -> text or JSON
  cli.py           the flightlog-doctor command
tests/
  dataflash.py     writes small synthetic .bin files, so tests never need a real log
```

A check only sees a `Log` with `log.get("VIBE")` returning a list of dicts. You don't need to know
pymavlink to write one, and you can test it with hand-made rows.

## Contributing

Pick an issue labelled
[`good first issue`](https://github.com/devharborhq/flightlog-doctor/labels/good%20first%20issue),
say in a comment that you're taking it, and see [CONTRIBUTING.md](CONTRIBUTING.md). Questions are
welcome in the issues or in our Telegram group [DevHarbor](https://t.me/+t1qJ_32133FjNjNk), which
has a Drones & Aviation topic.

Crash logs you already understand in hindsight are very useful: describe what happened in an issue
and what the tool should have caught. Please don't attach real logs publicly, they contain your
home location; a short description of what the log showed is enough to write a test.

## Scope

For civilian and hobby flying: hobby drones, survey and mapping, research and education.

## License

MIT
