"""Shared pytest fixtures available to every test in the project."""

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User


@pytest.fixture
def api_client():
    """An HTTP client for calling the API in tests (no network involved)."""
    return APIClient()


@pytest.fixture
def user(db):
    """A regular, active user saved in the test database."""
    return User.objects.create_user(
        email="user@example.com", password="test-password-123"
    )


@pytest.fixture
def other_user(db):
    """A second user, for tenant isolation tests."""
    return User.objects.create_user(
        email="other@example.com", password="test-password-123"
    )
