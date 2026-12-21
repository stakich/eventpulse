"""Tests for our User admin configuration (email instead of username)."""

from django.urls import reverse

from apps.accounts.models import User


def test_user_admin_pages_render(admin_client, user):
    for url in [
        reverse("admin:accounts_user_changelist"),
        reverse("admin:accounts_user_add"),
        reverse("admin:accounts_user_change", args=[user.pk]),
    ]:
        assert admin_client.get(url).status_code == 200, url


def test_user_admin_creates_user_with_normalized_email(admin_client):
    response = admin_client.post(
        reverse("admin:accounts_user_add"),
        {
            "email": "New@Example.com",
            "usable_password": "true",
            "password1": "a-strong-pass-42",
            "password2": "a-strong-pass-42",
        },
    )

    assert response.status_code == 302
    created = User.objects.get(email="new@example.com")
    assert created.check_password("a-strong-pass-42")
