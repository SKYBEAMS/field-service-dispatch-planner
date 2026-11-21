"""Deterministic gates for normalized facts; no AI calls or assignments.

The interpreter/route evaluator supplies facts, not permission to bypass
these gates. A pass requires every named gate. Unknown facts remain review items.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from enum import Enum
from typing import Mapping, Sequence


class Status(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    REVIEW = "review"


@dataclass(frozen=True)
class Gate:
    name: str
    status: Status
    reason: str
    source: str


@dataclass(frozen=True)
class Eligibility:
    status: Status
    gates: tuple[Gate, ...]


REQUIRED_GATES = frozenset({
    "interpretation", "availability", "certificates", "experience", "rest",
    "daily_limit", "overtime", "arrival", "gas_safety", "travel", "overlap",
})


def fact_gate(name: str, fact: bool | None, source: str, explanation: str) -> Gate:
    if type(fact) is bool:
        return Gate(name, Status.PASS if fact else Status.FAIL, explanation, source)
    return Gate(name, Status.REVIEW, f"Unconfirmed: {explanation}", source)


def evaluate_eligibility(gates: Sequence[Gate]) -> Eligibility:
    """All gates must be supplied once, and all must pass before ranking."""
    items = tuple(gates)
    names = [g.name for g in items]
    if len(names) != len(set(names)):
        raise ValueError("Duplicate eligibility gates.")
    if set(names) - REQUIRED_GATES:
        raise ValueError("Unknown eligibility gate.")
    if any(not isinstance(g.status, Status) for g in items):
        raise ValueError("Gate status must be a Status value.")
    missing = sorted(REQUIRED_GATES - set(names))
    items += tuple(Gate(n, Status.REVIEW, "Gate has not been evaluated.", "required gates") for n in missing)
    status = Status.FAIL if any(g.status == Status.FAIL for g in items) else (
        Status.REVIEW if any(g.status == Status.REVIEW for g in items) else Status.PASS
    )
    return Eligibility(status, tuple(sorted(items, key=lambda g: g.name)))

