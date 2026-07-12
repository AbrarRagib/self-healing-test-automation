"""Records self-healing events so a run can report what broke and how it recovered."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import List


@dataclass
class HealingEvent:
    """One recovery: the primary strategy failed, a fallback succeeded."""

    element_name: str
    failed_strategy: str
    healed_strategy: str
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
    )

    def __str__(self) -> str:
        return (
            f"[HEALED] '{self.element_name}': "
            f"'{self.failed_strategy}' failed -> recovered via '{self.healed_strategy}'"
        )


class HealingLog:
    """Collects healing events during a test run."""

    def __init__(self) -> None:
        self._events: List[HealingEvent] = []

    def record(self, element_name: str, failed_strategy: str, healed_strategy: str) -> HealingEvent:
        event = HealingEvent(element_name, failed_strategy, healed_strategy)
        self._events.append(event)
        return event

    @property
    def events(self) -> List[HealingEvent]:
        return list(self._events)

    def __len__(self) -> int:
        return len(self._events)

    def summary(self) -> str:
        if not self._events:
            return "No healing was required — all primary locators resolved."
        lines = [f"{len(self._events)} element(s) self-healed during this run:"]
        lines.extend(f"  - {event}" for event in self._events)
        return "\n".join(lines)
