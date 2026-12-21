"""Business logic for user accounts."""

from django.db import IntegrityError, transaction

from apps.accounts.models import User


class EmailAlreadyRegistered(Exception):
    """The email address already belongs to an existing user."""


def register_user(*, email: str, password: str) -> User:
    """Create a user and let the database unique constraint reject duplicates.

    No "exists?" check first: two concurrent requests could both pass it.
    """
    try:
        with transaction.atomic():
            return User.objects.create_user(email=email, password=password)
    except IntegrityError as exc:
        raise EmailAlreadyRegistered from exc
