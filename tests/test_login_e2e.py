"""End-to-end demo: the self-healing locator survives a renamed button id.

These tests use Playwright against the bundled local page in ``demo_app/``.
They auto-skip if Playwright (or its browser binaries) are not installed, so the
core unit suite always runs in CI while the full E2E runs where browsers exist.

Install browsers once with:  playwright install chromium
"""
from __future__ import annotations

from pathlib import Path

import pytest

playwright_api = pytest.importorskip("playwright.sync_api")

from self_healing import HealingLog, SelfHealingLocator, Strategy  # noqa: E402
from self_healing.locator import PlaywrightResolver  # noqa: E402

DEMO_PAGE = (Path(__file__).parent.parent / "demo_app" / "index.html").resolve()


@pytest.fixture()
def page():
    with playwright_api.sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception as exc:  # pragma: no cover - missing browser binary
            pytest.skip(f"Chromium not available: {exc}")
        page = browser.new_page()
        page.goto(DEMO_PAGE.as_uri())
        yield page
        browser.close()


def test_login_succeeds_via_healed_locator(page):
    log = HealingLog()
    locator = SelfHealingLocator(PlaywrightResolver(page), log)

    # The button's id was renamed to #submit-login-v2, so #login-btn is stale.
    # The data-testid fallback keeps the test alive.
    username = locator.locate(
        "username",
        [Strategy("id", "#username"), Strategy("testid", "[data-testid=username-input]")],
    )
    password = locator.locate(
        "password",
        [Strategy("id", "#password"), Strategy("testid", "[data-testid=password-input]")],
    )
    login_button = locator.locate(
        "login button",
        [
            Strategy("id", "#login-btn"),  # stale on purpose
            Strategy("testid", "[data-testid=login-submit]"),
        ],
    )

    username.fill("qa@example.com")
    password.fill("secret123")
    login_button.click()

    result = page.locator("[data-testid=result]")
    assert "Welcome back" in result.inner_text()

    # The login button should have self-healed exactly once.
    assert len(log) == 1
    assert "login-btn" in log.events[0].failed_strategy


def test_no_healing_when_primary_is_valid(page):
    log = HealingLog()
    locator = SelfHealingLocator(PlaywrightResolver(page), log)
    locator.locate(
        "username", [Strategy("id", "#username")]
    )
    assert len(log) == 0
