"""Unit tests for the self-healing logic (no browser required)."""
import pytest

from self_healing import (
    CallableResolver,
    ElementNotFoundError,
    HealingLog,
    SelfHealingLocator,
    Strategy,
)


def make_resolver(present_selectors):
    """Return a resolver where only `present_selectors` resolve to a handle."""
    present = set(present_selectors)
    return CallableResolver(lambda sel: object() if sel in present else None)


def test_primary_selector_resolves_without_healing():
    resolver = make_resolver({"#login-btn"})
    log = HealingLog()
    locator = SelfHealingLocator(resolver, log)

    handle = locator.locate(
        "login button",
        [Strategy("id", "#login-btn"), Strategy("testid", "[data-testid=login]")],
    )

    assert handle is not None
    assert len(log) == 0  # nothing needed healing


def test_falls_back_and_records_healing():
    # Primary #login-btn is gone; the data-testid fallback still works.
    resolver = make_resolver({"[data-testid=login-submit]"})
    log = HealingLog()
    locator = SelfHealingLocator(resolver, log)

    handle = locator.locate(
        "login button",
        [
            Strategy("id", "#login-btn"),
            Strategy("testid", "[data-testid=login-submit]"),
        ],
    )

    assert handle is not None
    assert len(log) == 1
    event = log.events[0]
    assert event.element_name == "login button"
    assert "login-btn" in event.failed_strategy
    assert "login-submit" in event.healed_strategy


def test_uses_first_matching_fallback_in_order():
    resolver = make_resolver({".third", ".second"})
    log = HealingLog()
    locator = SelfHealingLocator(resolver, log)

    locator.locate(
        "widget",
        [Strategy("a", "#first"), Strategy("b", ".second"), Strategy("c", ".third")],
    )
    # Should heal to `.second`, the earliest available fallback.
    assert log.events[0].healed_strategy.endswith("(.second)")


def test_raises_when_nothing_matches():
    resolver = make_resolver(set())
    locator = SelfHealingLocator(resolver)
    with pytest.raises(ElementNotFoundError) as exc:
        locator.locate("missing", [Strategy("id", "#nope"), Strategy("css", ".gone")])
    assert "missing" in str(exc.value)


def test_empty_strategies_raises_value_error():
    locator = SelfHealingLocator(make_resolver(set()))
    with pytest.raises(ValueError):
        locator.locate("x", [])


def test_log_summary_text():
    resolver = make_resolver({".fallback"})
    log = HealingLog()
    SelfHealingLocator(resolver, log).locate(
        "btn", [Strategy("id", "#primary"), Strategy("css", ".fallback")]
    )
    assert "self-healed" in log.summary()
