"""Command line entry point:  flightlog-doctor check flight.bin [--json]"""
from __future__ import annotations

import argparse
import sys

from . import __version__, checks, report
from .checks import PROBLEM
from .log import read


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="flightlog-doctor",
                                description="Plain-language health report for drone flight logs.")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("check", help="check a log and print a report")
    c.add_argument("log", help="ArduPilot .bin log")
    c.add_argument("--json", action="store_true", help="machine-readable output")
    args = p.parse_args(argv)

    try:
        log = read(args.log, checks.needed_types())
    except (OSError, ValueError, NotImplementedError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    results = checks.run_all(log)
    if args.json:
        print(report.as_json(results, args.log, log.duration))
    else:
        print(report.text(results, args.log, log.duration))
    return 1 if any(r.status == PROBLEM for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
