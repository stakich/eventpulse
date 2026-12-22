"""Tests for the members API: permissions, isolation and the single owner."""

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.organizations.models import Membership
from apps.organizations.services import create_organization

Role = Membership.Role


@pytest.fixture
def client(api_client, user):
    """An API client logged in as ``user``."""
    api_client.force_login(user)
    return api_client


@pytest.fixture
def organization(other_user):
    """An organization owned by ``other_user``."""
    return create_organization(name="BookShop", owner=other_user)


@pytest.fixture
def ivan(db):
    return User.objects.create_user(
        email="ivan@example.com", password="test-password-123"
    )


def join(organization, user, role):
    return Membership.objects.create(organization=organization, user=user, role=role)


def list_url(organization):
    return reverse("member-list", args=[organization.pk])


def detail_url(organization, membership):
    return reverse("member-detail", args=[organization.pk, membership.pk])


def test_any_member_can_list_members(client, organization, user):
    join(organization, user, Role.VIEWER)

    response = client.get(list_url(organization))

    assert response.status_code == 200
    assert [(m["email"], m["role"]) for m in response.json()["results"]] == [
        ("other@example.com", "owner"),
        ("user@example.com", "viewer"),
    ]


def test_foreign_organization_returns_404_for_every_action(client, organization, ivan):
    target = join(organization, ivan, Role.VIEWER)
    body = {"email": "user@example.com", "role": "owner"}

    assert client.get(list_url(organization)).status_code == 404
    assert client.post(list_url(organization), body).status_code == 404
    url = detail_url(organization, target)
    assert client.patch(url, {"role": "admin"}).status_code == 404
    assert client.delete(url).status_code == 404
    target.refresh_from_db()
    assert target.role == Role.VIEWER


def test_membership_of_another_organization_is_not_reachable(
    client, organization, user, ivan
):
    mine = create_organization(name="Mine", owner=user)
    foreign = join(organization, ivan, Role.VIEWER)

    url = detail_url(mine, foreign)

    assert client.patch(url, {"role": "admin"}).status_code == 404
    assert client.delete(url).status_code == 404
    foreign.refresh_from_db()
    assert foreign.role == Role.VIEWER


def test_admin_adds_changes_and_removes_a_member(client, organization, user, ivan):
    join(organization, user, Role.ADMIN)

    created = client.post(
        list_url(organization), {"email": ivan.email, "role": "viewer"}
    )
    assert created.status_code == 201
    assert created.json()["email"] == ivan.email
    membership = organization.memberships.get(user=ivan)
    url = detail_url(organization, membership)

    changed = client.patch(url, {"role": "member"})
    assert changed.status_code == 200
    assert changed.json()["role"] == "member"

    assert client.delete(url).status_code == 204
    assert not organization.memberships.filter(user=ivan).exists()


@pytest.mark.parametrize("role", [Role.MEMBER, Role.VIEWER])
def test_member_and_viewer_cannot_manage_members(
    client, organization, user, ivan, role
):
    join(organization, user, role)
    target = join(organization, ivan, Role.VIEWER)
    body = {"email": "nobody@example.com", "role": "viewer"}

    assert client.post(list_url(organization), body).status_code == 403
    url = detail_url(organization, target)
    assert client.patch(url, {"role": "admin"}).status_code == 403
    assert client.delete(url).status_code == 403


def test_admin_cannot_change_or_remove_the_owner(
    client, organization, user, other_user
):
    join(organization, user, Role.ADMIN)
    url = detail_url(organization, organization.memberships.get(user=other_user))

    assert client.patch(url, {"role": "viewer"}).status_code == 403
    assert client.delete(url).status_code == 403
    assert organization.memberships.get(user=other_user).role == Role.OWNER


def test_owner_cannot_leave_the_organization_without_an_owner(client, user):
    organization = create_organization(name="Mine", owner=user)
    url = detail_url(organization, organization.memberships.get())

    assert client.patch(url, {"role": "admin"}).status_code == 403
    assert client.delete(url).status_code == 403
    assert organization.memberships.get().role == Role.OWNER


def test_owner_role_cannot_be_given(client, user, ivan):
    organization = create_organization(name="Mine", owner=user)
    target = join(organization, ivan, Role.ADMIN)

    response = client.patch(detail_url(organization, target), {"role": "owner"})

    assert response.status_code == 403
    target.refresh_from_db()
    assert target.role == Role.ADMIN


@pytest.mark.parametrize(
    "body",
    [
        {"email": "ivan@example.com", "role": "superadmin"},
        {"email": "nobody@example.com", "role": "viewer"},
        {"email": "user@example.com", "role": "viewer"},
        {"email": "ivan@example.com"},
    ],
)
def test_invalid_additions_return_400(client, user, ivan, body):
    organization = create_organization(name="Mine", owner=user)

    assert client.post(list_url(organization), body).status_code == 400
    assert organization.memberships.count() == 1


def test_admin_cannot_manage_other_admins(client, organization, user, ivan):
    join(organization, user, Role.ADMIN)
    other_admin = join(organization, ivan, Role.ADMIN)
    url = detail_url(organization, other_admin)

    assert client.patch(url, {"role": "viewer"}).status_code == 403
    assert client.delete(url).status_code == 403
    other_admin.refresh_from_db()
    assert other_admin.role == Role.ADMIN


def test_admin_cannot_appoint_admins(client, organization, user, ivan):
    join(organization, user, Role.ADMIN)
    body = {"email": ivan.email, "role": "admin"}
    assert client.post(list_url(organization), body).status_code == 403

    target = join(organization, ivan, Role.MEMBER)
    url = detail_url(organization, target)
    assert client.patch(url, {"role": "admin"}).status_code == 403


def test_owner_appoints_demotes_and_removes_admins(client, user, ivan):
    organization = create_organization(name="Mine", owner=user)
    body = {"email": ivan.email, "role": "admin"}
    assert client.post(list_url(organization), body).status_code == 201
    url = detail_url(organization, organization.memberships.get(user=ivan))

    assert client.patch(url, {"role": "member"}).status_code == 200
    assert client.patch(url, {"role": "admin"}).status_code == 200
    assert client.delete(url).status_code == 204


@pytest.mark.parametrize(
    ("role", "status_code"),
    [(Role.VIEWER, 204), (Role.MEMBER, 204), (Role.ADMIN, 403)],
)
def test_members_and_viewers_can_leave(client, organization, user, role, status_code):
    url = detail_url(organization, join(organization, user, role))

    assert client.delete(url).status_code == status_code
    assert organization.memberships.filter(user=user).exists() == (status_code == 403)


def test_owner_account_cannot_be_deleted(admin_client, user, other_user):
    organization = create_organization(name="Mine", owner=user)
    join(organization, other_user, Role.MEMBER)
    url = "admin:accounts_user_delete"

    refused = admin_client.post(reverse(url, args=[user.pk]), {"post": "yes"})
    assert refused.status_code == 200
    assert organization.memberships.get(user=user).role == Role.OWNER

    admin_client.post(reverse(url, args=[other_user.pk]), {"post": "yes"})
    assert not User.objects.filter(pk=other_user.pk).exists()
