"""Small immutable records shared by the CLI, workers and reporters."""
from dataclasses import dataclass, field


class Unclear(Exception):
    """Human-readable, output-safe reason that a comparison is inconclusive."""


@dataclass(frozen=True)
class Variant:
    label: str
    changes: dict[str, bytes]


@dataclass(frozen=True)
class Plan:
    files: dict[str, bytes]
    tests: tuple[str, ...]
    extra: tuple[str, ...]
    variants: tuple[Variant, ...]
    engine: str
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class Observation:
    names: tuple[str, ...]
    failures: tuple[str, ...]


@dataclass(frozen=True)
class Result:
    change: str
    suite: str
    status: str
    total: int = 0
    failures: tuple[str, ...] = ()
    new_failures: tuple[str, ...] = ()
    reason: str = ""


@dataclass
class Report:
    engine: str
    repeats: int
    rows: list[Result] = field(default_factory=list)
    notes: tuple[str, ...] = ()
    error: str = ""

    @property
    def code(self):
        if self.error or not self.rows or any(r.status == "inconclusive" for r in self.rows):
            return 2
        # Each variant's last row is the proposed suite when one is supplied.
        final = {r.change: r.status for r in self.rows}
        return 0 if all(status == "detected" for status in final.values()) else 1
