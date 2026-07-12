<h1 align="center">🔧 Self-Healing Test Automation</h1>

<p align="center">
  <b>UI tests that don't break the moment a developer renames an <code>id</code>.</b>
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/python-3.9%2B-blue">
  <img alt="Playwright" src="https://img.shields.io/badge/Playwright-2EAD33">
  <img alt="CI" src="https://img.shields.io/badge/CI-GitHub%20Actions-brightgreen">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-green">
</p>

---

## The problem

Flaky UI tests are usually not flaky — they're **brittle**. A test pinned to
`#login-btn` breaks the instant someone renames that button to
`#submit-login-v2`, even though the button still works perfectly. Teams then
waste hours fixing tests instead of finding bugs.

## The idea

Describe each element with an **ordered list of locator strategies** instead of a
single selector. The locator tries them in order. If the preferred selector
fails but a fallback still matches, the element is found **and the recovery is
logged**, so the team can fix the primary selector on their own schedule — the
suite stays green in the meantime.

```python
login_button = locator.locate(
    "login button",
    [
        Strategy("id", "#login-btn"),                 # preferred (now stale)
        Strategy("testid", "[data-testid=login-submit]"),  # resilient fallback
    ],
)
# -> [HEALED] 'login button': 'id (#login-btn)' failed -> recovered via 'testid (...)'
```

## ✨ Highlights

- **Self-healing locator** with ordered fallback strategies.
- **Healing report** — every recovery is recorded (what broke, what saved it, when).
- **Framework-decoupled core** — the healing logic resolves against any
  `query(selector)` provider, so it's fully **unit-testable without a browser**.
- **Real Playwright E2E** against a bundled local demo page whose button `id`
  was deliberately renamed to trigger healing.
- **Two-stage CI**: fast unit tests on every push + a full Playwright job.

## 🚀 Quickstart

```bash
git clone https://github.com/<your-username>/self-healing-test-automation.git
cd self-healing-test-automation

# Core unit tests — instant, no browser needed
pip install pytest
PYTHONPATH=src pytest tests/test_locator_logic.py -q

# Full end-to-end demo
pip install -r requirements-dev.txt
playwright install chromium
PYTHONPATH=src pytest tests/test_login_e2e.py -q
```

## 🧩 Architecture

```
        ┌────────────────────┐
        │ SelfHealingLocator │  ordered strategies + healing log
        └─────────┬──────────┘
                  │ query(selector)
        ┌─────────▼──────────┐        ┌─────────────────────┐
        │      Resolver      │◀───────│ PlaywrightResolver  │  (real browser)
        │     (protocol)     │◀───────│ CallableResolver    │  (tests/scripts)
        └────────────────────┘        └─────────────────────┘
```

Because the locator only depends on the small `Resolver` protocol, the same
healing logic runs against a real Playwright `Page` in E2E tests and against a
lightweight fake in unit tests — no browser required for the core suite.

## 📁 Project structure

```
self-healing-test-automation/
├── src/self_healing/
│   ├── locator.py       # SelfHealingLocator + resolvers
│   └── healing_log.py   # HealingEvent / HealingLog reporting
├── demo_app/index.html  # local page with a renamed button id
├── tests/
│   ├── test_locator_logic.py  # unit (no browser)
│   └── test_login_e2e.py      # Playwright E2E
└── .github/workflows/ci.yml
```

## 💡 Extending it

Add more strategy types (ARIA role + name, visible text, relative XPath),
persist the healing log to JSON for trend dashboards, or fail the build when the
heal count crosses a threshold so drift can't accumulate forever.

## 📝 License

MIT — see [LICENSE](LICENSE).
