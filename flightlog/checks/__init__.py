"""All checks. Each check is a module with `NAME`, `NEEDS` (message types it reads) and
`check(log) -> Result`. Add a new one by creating a module and listing it in ALL below."""
from __future__ import annotations

from dataclasses import dataclass, field

OK, WARN, PROBLEM, SKIP = "ok", "warn", "problem", "skip"
ORDER = {PROBLEM: 0, WARN: 1, OK: 2, SKIP: 3}


@dataclass
class Result:
    name: str                       # "Vibration"
    status: str                     # ok / warn / problem / skip
    summary: str                    # one line, plain language
    details: list[str] = field(default_factory=list)   # numbers behind the summary
    cause: str | None = None        # what usually causes this, when status is warn/problem
    docs: str | None = None         # where to read more

    def to_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items() if v not in (None, [])}


from . import vibration  # noqa: E402

ALL = [vibration]


def needed_types() -> set[str]:
    return {t for c in ALL for t in c.NEEDS}


def run_all(log) -> list[Result]:
    results = []
    for c in ALL:
        try:
            results.append(c.check(log))
        except Exception as e:  # one broken check must not hide the others
            results.append(Result(c.NAME, SKIP, f"check crashed: {e!r}"))
    return results
