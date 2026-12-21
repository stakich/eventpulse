"""Tests for the session authentication API: our flows and security choices."""

import threading

import pytest
from django.db import connection
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts import services
from apps.accounts.models import User

PASSWORD = "test-password-123"


@pytest.mark.django_db
def test_register_creates_user_without_exposing_password(api_client):
    response = api_client.post(
        reverse("auth-register"),
        {"email": "New@Example.com", "password": "a-strong-pass-42"},
    )

    assert response.status_code == 201
    assert response.json() == {"id": response.json()["id"], "email": "new@example.com"}
    assert User.objects.get(email="new@example.com").check_password("a-strong-pass-42")


def test_register_rejects_existing_email_in_any_case(api_client, user):
    response = api_client.post(
        reverse("auth-register"), {"email": "USER@example.com", "password": PASSWORD}
    )

    assert response.status_code == 400
    assert "email" in response.json()


@pytest.mark.django_db
def test_register_applies_password_validators(api_client):
    response = api_client.post(
        reverse("auth-register"), {"email": "new@example.com", "password": "password"}
    )

    assert response.status_code == 400
    assert "password" in response.json()
    assert not User.objects.exists()


def test_login_starts_session_and_me_returns_user(api_client, user):
    response = api_client.post(
        reverse("auth-login"), {"email": "User@Example.com", "password": PASSWORD}
    )

    assert response.status_code == 200
    me = api_client.get(reverse("auth-me"))
    assert me.status_code == 200
    assert me.json() == {"id": user.id, "email": "user@example.com"}


@pytest.mark.parametrize(
    ("email", "password"),
    [("user@example.com", "wrong-password"), ("nobody@example.com", PASSWORD)],
)
def test_login_failure_does_not_reveal_which_part_was_wrong(
    api_client, user, email, password
):
    response = api_client.post(
        reverse("auth-login"), {"email": email, "password": password}
    )

    assert response.status_code == 400
    assert response.json() == {"detail": "Invalid email or password."}


def test_login_rejects_inactive_user(api_client, user):
    user.is_active = False
    user.save()

    response = api_client.post(
        reverse("auth-login"), {"email": "user@example.com", "password": PASSWORD}
    )

    assert response.status_code == 400


def test_logout_ends_session(api_client, user):
    api_client.force_login(user)

    response = api_client.post(reverse("auth-logout"))

    assert response.status_code == 204
    assert api_client.get(reverse("auth-me")).status_code == 403


@pytest.mark.parametrize("url_name", ["auth-login", "auth-register"])
def test_anonymous_endpoints_require_csrf_token(user, url_name):
    client = APIClient(enforce_csrf_checks=True)
    body = {"email": "user@example.com", "password": PASSWORD}

    assert client.post(reverse(url_name), body).status_code == 403

    client.get(reverse("auth-csrf"))
    token = client.cookies["csrftoken"].value
    response = client.post(reverse(url_name), body, HTTP_X_CSRFTOKEN=token)
    assert response.status_code != 403


def test_logout_requires_csrf_token(user):
    client = APIClient(enforce_csrf_checks=True)
    client.force_login(user)

    assert client.post(reverse("auth-logout")).status_code == 403


@pytest.mark.django_db(transaction=True)
def test_concurrent_registration_with_same_email_creates_one_user():
    barrier = threading.Barrier(2)
    outcomes = []

    def register():
        barrier.wait()
        try:
            services.register_user(email="race@example.com", password=PASSWORD)
            outcomes.append("created")
        except services.EmailAlreadyRegistered:
            outcomes.append("duplicate")
        finally:
            connection.close()

    threads = [threading.Thread(target=register) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted(outcomes) == ["created", "duplicate"]
    assert User.objects.filter(email="race@example.com").count() == 1
