"""Self-healing test automation toolkit."""
from .healing_log import HealingEvent, HealingLog
from .locator import (
    CallableResolver,
    ElementNotFoundError,
    PlaywrightResolver,
    SelfHealingLocator,
    Strategy,
    build_resolver,
)

__version__ = "1.0.0"
__all__ = [
    "SelfHealingLocator",
    "Strategy",
    "ElementNotFoundError",
    "PlaywrightResolver",
    "CallableResolver",
    "build_resolver",
    "HealingLog",
    "HealingEvent",
]
