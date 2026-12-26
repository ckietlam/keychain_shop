"""Keep test data and local throttle counters isolated between cases."""

from unittest.mock import patch

import pytest
from django.core.cache import cache
from django.db import connection


@pytest.fixture(scope="session")
def django_db_setup(django_db_setup, django_db_blocker):
    """Windows MySQL can return lowercase names for mixed-case model tables.

    Match those names during Django's test flush, including after race tests.
    Only adjust the test connection, never a running application.
    """
    if connection.vendor == "mysql":
        with django_db_blocker.unblock(), connection.cursor() as cursor:
            cursor.execute("SELECT @@lower_case_table_names")
            lowercase = cursor.fetchone()[0] == 1
        if lowercase:
            with patch.object(
                connection.introspection, "identifier_converter", str.lower
            ):
                yield
            return
    yield


@pytest.fixture(autouse=True)
def reset_limits():
    """Clear test process cache before each case."""
    cache.clear()
