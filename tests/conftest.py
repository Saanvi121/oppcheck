"""Shared test setup: each test starts with no tripped AI circuit breaker and no stale AI error."""

import pytest


@pytest.fixture(autouse=True)
def _fresh_ai_state():
    from oppcheck import demo
    demo._CIRCUIT["until"] = 0.0
    demo.LAST_AI_ERROR.clear()
    yield
    demo._CIRCUIT["until"] = 0.0
    demo.LAST_AI_ERROR.clear()
