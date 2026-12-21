"""Business logic for organizations."""

from django.db import transaction

from apps.organizations.models import Membership, Organization


def create_organization(*, name: str, owner) -> Organization:
    with transaction.atomic():
        organization = Organization.objects.create(name=name)
        Membership.objects.create(
            organization=organization, user=owner, role=Membership.Role.OWNER
        )
    return organization
