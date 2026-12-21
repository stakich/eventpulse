"""Tests for organizations, memberships and create_organization."""

import uuid

import pytest
from django.db import IntegrityError, transaction
from django.urls import reverse

from apps.accounts.models import User
from apps.organizations.models import Membership, Organization
from apps.organizations.services import create_organization

pytestmark = pytest.mark.django_db


def test_create_organization_makes_creator_the_only_owner(user):
    organization = create_organization(name="BookShop", owner=user)

    assert isinstance(organization.id, uuid.UUID)
    assert organization.name == "BookShop"
    membership = organization.memberships.get()
    assert membership.user == user
    assert membership.role == Membership.Role.OWNER


def test_create_organization_is_all_or_nothing():
    unsaved_user = User(email="ghost@example.com")

    with pytest.raises(ValueError):
        create_organization(name="BookShop", owner=unsaved_user)

    assert not Organization.objects.exists()


def test_user_can_belong_to_many_organizations(user):
    create_organization(name="First", owner=user)
    create_organization(name="Second", owner=user)

    assert user.memberships.count() == 2


def test_membership_is_unique_per_user_and_organization(user):
    organization = create_organization(name="BookShop", owner=user)

    with pytest.raises(IntegrityError), transaction.atomic():
        Membership.objects.create(
            user=user, organization=organization, role=Membership.Role.VIEWER
        )


def test_database_rejects_unknown_role(user):
    organization = create_organization(name="BookShop", owner=user)

    with pytest.raises(IntegrityError), transaction.atomic():
        organization.memberships.update(role="superadmin")


def test_roles_are_exactly_the_agreed_four():
    assert Membership.Role.values == ["owner", "admin", "member", "viewer"]


def test_organization_admin_pages_render(admin_client, user):
    organization = create_organization(name="BookShop", owner=user)

    for url in [
        reverse("admin:organizations_organization_changelist"),
        reverse("admin:organizations_organization_add"),
        reverse("admin:organizations_organization_change", args=[organization.pk]),
    ]:
        assert admin_client.get(url).status_code == 200, url
