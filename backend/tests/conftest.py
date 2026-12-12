"""Isolate local throttle counters."""

import pytest
from django.core.cache import cache


@pytest.fixture(autouse=True)
def reset_limits():
    """Clear test process cache before each case."""
    cache.clear()
