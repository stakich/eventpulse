"""Tests for moving ownership: always exactly one owner, also under concurrency."""

import threading

import pytest
from django.db import connection, transaction
from django.urls import reverse

from apps.accounts.models import User
from apps.organizations.models import Membership
from apps.organizations.services import (
    NotAllowed,
    change_role,
    create_organization,
    remove_member,
    transfer_ownership,
)

Role = Membership.Role
PASSWORD = "test-password-123"
CONFIRMED = {"password": PASSWORD}


@pytest.fixture
def client(api_client, user):
    """An API client logged in as ``user``, the owner."""
    api_client.force_login(user)
    return api_client


@pytest.fixture
def organization(user):
    return create_organization(name="BookShop", owner=user)


@pytest.fixture
def ivan(organization):
    """Ivan's membership in the organization."""
    account = User.objects.create_user(email="ivan@example.com", password=PASSWORD)
    return join(organization, account, Role.VIEWER)


def join(organization, user, role):
    return Membership.objects.create(organization=organization, user=user, role=role)


def transfer_url(organization, membership):
    return reverse("member-transfer-ownership", args=[organization.pk, membership.pk])


def roles(organization):
    return dict(organization.memberships.values_list("user__email", "role"))


def test_owner_transfers_ownership_and_becomes_admin(client, organization, ivan):
    response = client.post(transfer_url(organization, ivan), CONFIRMED)

    assert response.status_code == 200
    assert response.json()["email"] == "ivan@example.com"
    assert response.json()["role"] == "owner"
    assert roles(organization) == {
        "ivan@example.com": "owner",
        "user@example.com": "admin",
    }


@pytest.mark.parametrize("body", [{}, {"password": "wrong-password"}])
def test_transfer_needs_the_password_of_the_owner(client, organization, ivan, body):
    response = client.post(transfer_url(organization, ivan), body)

    assert response.status_code == 400
    assert "password" in response.json()
    assert roles(organization)["user@example.com"] == "owner"


def test_old_owner_cannot_take_ownership_back(client, organization, ivan, user):
    client.post(transfer_url(organization, ivan), CONFIRMED)
    mine = organization.memberships.get(user=user)

    assert client.post(transfer_url(organization, mine), CONFIRMED).status_code == 403


@pytest.mark.parametrize("role", [Role.ADMIN, Role.MEMBER, Role.VIEWER])
def test_only_the_owner_can_transfer(client, user, other_user, role):
    organization = create_organization(name="Shared", owner=other_user)
    mine = join(organization, user, role)

    assert client.post(transfer_url(organization, mine), CONFIRMED).status_code == 403
    assert roles(organization)["other@example.com"] == "owner"


def test_foreign_organization_and_foreign_membership_return_404(
    client, organization, other_user
):
    foreign = create_organization(name="Foreign", owner=other_user)
    membership = foreign.memberships.get()

    assert client.post(transfer_url(foreign, membership), CONFIRMED).status_code == 404
    assert (
        client.post(transfer_url(organization, membership), CONFIRMED).status_code
        == 404
    )
    assert roles(organization) == {"user@example.com": "owner"}


def test_ownership_cannot_go_to_a_deactivated_account(client, organization, ivan):
    ivan.user.is_active = False
    ivan.user.save()

    assert client.post(transfer_url(organization, ivan), CONFIRMED).status_code == 400
    assert roles(organization)["user@example.com"] == "owner"


def test_transfer_to_yourself_is_refused(client, organization):
    mine = organization.memberships.get()

    assert client.post(transfer_url(organization, mine), CONFIRMED).status_code == 400
    assert roles(organization) == {"user@example.com": "owner"}


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("action", ["remove", "demote", "transfer again"])
def test_changes_during_a_transfer_wait_and_then_are_refused(
    organization, user, ivan, other_user, action
):
    other = join(organization, other_user, Role.ADMIN)
    outcomes = []

    def interfere():
        try:
            if action == "remove":
                remove_member(
                    organization=organization, actor=other_user, membership_id=ivan.pk
                )
            elif action == "demote":
                change_role(
                    organization=organization,
                    actor=other_user,
                    membership_id=ivan.pk,
                    role=Role.MEMBER,
                )
            else:
                transfer_ownership(
                    organization=organization,
                    actor=user,
                    membership_id=other.pk,
                    password=PASSWORD,
                )
            outcomes.append("done")
        except NotAllowed:
            outcomes.append("refused")
        finally:
            connection.close()

    thread = threading.Thread(target=interfere)
    with transaction.atomic():
        transfer_ownership(
            organization=organization,
            actor=user,
            membership_id=ivan.pk,
            password=PASSWORD,
        )
        thread.start()
        thread.join(timeout=0.5)
        assert thread.is_alive()  # waits until the transfer is committed
    thread.join()

    assert outcomes == ["refused"]
    assert roles(organization) == {
        "ivan@example.com": "owner",
        "user@example.com": "admin",
        "other@example.com": "admin",
    }
