"""Smoke tests for the test infrastructure itself.

They verify that tests run against a real PostgreSQL server, use an isolated
test database, and cannot touch the database without explicitly asking for it.
"""

import pytest
from django.db import connection


@pytest.mark.django_db
def test_database_is_postgresql_17_or_newer():
    assert connection.vendor == "postgresql"
    assert connection.pg_version >= 170000


@pytest.mark.django_db
def test_tests_run_against_separate_test_database():
    assert connection.settings_dict["NAME"].startswith("test_")


def test_database_access_is_blocked_without_django_db_marker():
    with pytest.raises(RuntimeError, match="Database access not allowed"):
        connection.ensure_connection()
