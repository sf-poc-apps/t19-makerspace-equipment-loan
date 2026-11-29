"""Models and helpers shared between the routes and the tests."""
from __future__ import annotations

import datetime as dt


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def _clean(value: str | None, limit: int) -> str:
    return (value or "").strip()[:limit]


class LoanRequestIn:
    """Validated body for submitting a loan request."""

    def __init__(self, display_name: str = "", tool: str = "", start_date: str = "",
                 end_date: str = "", reason: str = ""):
        self.display_name = _clean(display_name, 80)
        self.tool = _clean(tool, 120)
        self.start_date = (start_date or "").strip()[:10]
        self.end_date = (end_date or "").strip()[:10]
        self.reason = _clean(reason, 1000)

    def validate(self) -> list[str]:
        errors = []
        if not self.display_name:
            errors.append("Display name is required.")
        if not self.tool:
            errors.append("Tool is required.")
        if not self.reason:
            errors.append("Reason is required.")
        try:
            start = dt.date.fromisoformat(self.start_date)
        except ValueError:
            start = None
            errors.append("Start date must be a valid ISO date (YYYY-MM-DD).")
        try:
            end = dt.date.fromisoformat(self.end_date)
        except ValueError:
            end = None
            errors.append("End date must be a valid ISO date (YYYY-MM-DD).")
        if start and end and end < start:
            errors.append("End date cannot be before the start date.")
        return errors

    def model_dump(self) -> dict:
        return {"display_name": self.display_name, "tool": self.tool,
                "start_date": self.start_date, "end_date": self.end_date, "reason": self.reason}


class DecisionIn:
    """A decision (approve or reject) plus a mandatory note."""

    def __init__(self, decision: str = "", note: str = ""):
        self.decision = decision
        self.note = _clean(note, 1000)

    def validate(self) -> list[str]:
        errors = []
        if self.decision not in ("approve", "reject"):
            errors.append("Unknown decision.")
        if not self.note:
            errors.append("A note is required.")
        return errors