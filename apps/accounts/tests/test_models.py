import pytest
from django.contrib.auth import authenticate, get_user_model
from django.db import IntegrityError, transaction

from apps.accounts.models import User

PASSWORD = "correct-horse-battery-staple"


def test_auth_user_model_is_custom_user():
    assert get_user_model() is User


@pytest.mark.django_db
def test_create_user_normalizes_email_and_hashes_password():
    user = User.objects.create_user(email="Alice@Example.COM", password=PASSWORD)

    assert user.email == "alice@example.com"
    assert user.password != PASSWORD
    assert user.check_password(PASSWORD)
    assert user.is_active
    assert not user.is_staff
    assert not user.is_superuser


@pytest.mark.django_db
def test_create_user_requires_email():
    with pytest.raises(ValueError, match="email address must be set"):
        User.objects.create_user(email="", password=PASSWORD)


@pytest.mark.django_db
def test_create_superuser_sets_admin_flags():
    admin = User.objects.create_superuser(email="admin@example.com", password=PASSWORD)

    assert admin.is_staff
    assert admin.is_superuser


@pytest.mark.django_db
def test_create_superuser_rejects_non_staff():
    with pytest.raises(ValueError, match="is_staff=True"):
        User.objects.create_superuser(
            email="admin@example.com", password=PASSWORD, is_staff=False
        )


@pytest.mark.django_db
def test_email_is_unique_regardless_of_case():
    User.objects.create_user(email="bob@example.com", password=PASSWORD)

    with pytest.raises(IntegrityError), transaction.atomic():
        User.objects.create_user(email="BOB@example.com", password=PASSWORD)


@pytest.mark.django_db
def test_database_rejects_non_lowercase_email():
    user = User.objects.create_user(email="carol@example.com", password=PASSWORD)

    # .update() bypasses the manager and model validation, so only the
    # database check constraint can stop it.
    with pytest.raises(IntegrityError), transaction.atomic():
        User.objects.filter(pk=user.pk).update(email="Carol@example.com")


@pytest.mark.django_db
def test_clean_lowercases_email():
    user = User(email="Dave@Example.com")
    user.clean()

    assert user.email == "dave@example.com"


@pytest.mark.django_db
def test_login_with_email_is_case_insensitive():
    User.objects.create_user(email="erin@example.com", password=PASSWORD)

    user = authenticate(username="ERIN@example.com", password=PASSWORD)

    assert user is not None
    assert user.email == "erin@example.com"


@pytest.mark.django_db
def test_login_fails_with_wrong_password():
    User.objects.create_user(email="frank@example.com", password=PASSWORD)

    assert authenticate(username="frank@example.com", password="wrong") is None
