"""A self-healing locator.

The core idea: instead of pinning a test to a single brittle selector, describe
an element with an *ordered list of strategies*. The locator tries each in turn.
If the primary selector fails (because a developer changed an ``id`` or moved a
class) but a fallback still matches, the element is found **and** the recovery is
recorded so the team can fix the primary selector later.

The engine is deliberately decoupled from Playwright: it resolves selectors
against any object exposing ``query(selector) -> handle | None``. That makes the
healing logic fully unit-testable without a browser, while the same class wraps a
real Playwright page in end-to-end tests (see ``PlaywrightResolver``).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, List, Optional, Protocol

from .healing_log import HealingLog


class Resolver(Protocol):
    """Anything that can turn a selector into an element handle (or None)."""

    def query(self, selector: str) -> Optional[object]:
        ...


@dataclass(frozen=True)
class Strategy:
    """A single named way to find an element, e.g. ('id', '#login-btn')."""

    name: str
    selector: str


class ElementNotFoundError(LookupError):
    """Raised when no strategy — primary or fallback — can locate the element."""


class SelfHealingLocator:
    """Resolve an element via ordered strategies, healing when the primary fails."""

    def __init__(self, resolver: Resolver, log: Optional[HealingLog] = None) -> None:
        self.resolver = resolver
        # NOTE: use an explicit None check — HealingLog defines __len__, so an
        # empty (but valid) log passed by the caller is falsy and `log or ...`
        # would wrongly discard it.
        self.log = log if log is not None else HealingLog()

    def locate(self, element_name: str, strategies: List[Strategy]) -> object:
        """Return the first matching handle, recording a heal if a fallback was used.

        Args:
            element_name: Human-readable name used in healing reports.
            strategies: Ordered candidates; index 0 is the preferred selector.

        Raises:
            ValueError: if ``strategies`` is empty.
            ElementNotFoundError: if nothing matches.
        """
        if not strategies:
            raise ValueError("At least one strategy is required.")

        primary = strategies[0]
        for index, strategy in enumerate(strategies):
            handle = self.resolver.query(strategy.selector)
            if handle is not None:
                if index > 0:
                    # Primary failed; a fallback saved us — record it.
                    self.log.record(
                        element_name=element_name,
                        failed_strategy=f"{primary.name} ({primary.selector})",
                        healed_strategy=f"{strategy.name} ({strategy.selector})",
                    )
                return handle

        tried = ", ".join(f"{s.name}:{s.selector}" for s in strategies)
        raise ElementNotFoundError(
            f"Could not locate '{element_name}'. Tried {len(strategies)} strategies: {tried}"
        )


class PlaywrightResolver:
    """Adapts a Playwright ``Page`` to the ``Resolver`` protocol.

    A selector resolves to a handle only if exactly one *visible* element matches,
    which avoids silently healing onto the wrong element.
    """

    def __init__(self, page: object):
        self.page = page

    def query(self, selector: str) -> Optional[object]:
        try:
            locator = self.page.locator(selector)
            if locator.count() == 1 and locator.is_visible():
                return locator
        except Exception:
            return None
        return None


def build_resolver(page: object) -> PlaywrightResolver:
    """Convenience factory for the common Playwright case."""
    return PlaywrightResolver(page)


# A tiny functional resolver useful for tests and simple scripts.
class CallableResolver:
    """Wraps a ``selector -> handle | None`` function as a Resolver."""

    def __init__(self, fn: Callable[[str], Optional[object]]):
        self._fn = fn

    def query(self, selector: str) -> Optional[object]:
        return self._fn(selector)
