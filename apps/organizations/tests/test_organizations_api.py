"""Tests for the organizations API, above all tenant isolation."""

import uuid

import pytest
from django.urls import reverse

from apps.organizations.models import Membership, Organization
from apps.organizations.services import create_organization

LIST_URL = reverse("organization-list")


def detail_url(organization_id):
    return reverse("organization-detail", args=[organization_id])


@pytest.fixture
def client(api_client, user):
    """An API client logged in as ``user``."""
    api_client.force_login(user)
    return api_client


def test_list_returns_only_my_organizations(client, user, other_user):
    create_organization(name="Mine", owner=user)
    create_organization(name="Foreign", owner=other_user)

    response = client.get(LIST_URL)

    assert response.status_code == 200
    assert [item["name"] for item in response.json()["results"]] == ["Mine"]


def test_viewer_can_list_and_retrieve_the_organization(client, user, other_user):
    organization = create_organization(name="Shared", owner=other_user)
    Membership.objects.create(
        user=user, organization=organization, role=Membership.Role.VIEWER
    )

    assert client.get(LIST_URL).json()["count"] == 1
    assert client.get(detail_url(organization.id)).status_code == 200


def test_retrieve_returns_the_agreed_fields(client, user):
    organization = create_organization(name="BookShop", owner=user)

    response = client.get(detail_url(organization.id))

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"id", "name", "created_at"}
    assert body["id"] == str(organization.id)
    assert body["name"] == "BookShop"


def test_foreign_organization_looks_like_a_missing_one(client, other_user):
    foreign = create_organization(name="Foreign", owner=other_user)

    foreign_response = client.get(detail_url(foreign.id))
    missing_response = client.get(detail_url(uuid.uuid4()))

    assert foreign_response.status_code == 404
    assert missing_response.status_code == 404
    assert foreign_response.json() == missing_response.json()


def test_create_makes_the_current_user_owner(client, user):
    response = client.post(LIST_URL, {"name": "BookShop"})

    assert response.status_code == 201
    organization = Organization.objects.get()
    assert response.json()["id"] == str(organization.id)
    assert response.json()["name"] == "BookShop"
    membership = organization.memberships.get()
    assert membership.user == user
    assert membership.role == Membership.Role.OWNER


@pytest.mark.parametrize("name", ["", "   ", "x" * 101])
def test_create_rejects_invalid_name(client, name):
    response = client.post(LIST_URL, {"name": name})

    assert response.status_code == 400
    assert "name" in response.json()
    assert not Organization.objects.exists()


@pytest.mark.parametrize("method", ["put", "patch", "delete"])
def test_changing_and_deleting_are_not_available(client, user, method):
    organization = create_organization(name="BookShop", owner=user)

    response = getattr(client, method)(detail_url(organization.id), {"name": "X"})

    assert response.status_code == 405
    organization.refresh_from_db()
    assert organization.name == "BookShop"


def test_list_is_sorted_by_name_and_paginated(client, user):
    for number in reversed(range(21)):
        create_organization(name=f"Org {number:02}", owner=user)

    first = client.get(LIST_URL).json()
    second = client.get(LIST_URL, {"page": 2}).json()

    assert first["count"] == 21
    assert [item["name"] for item in first["results"]] == [
        f"Org {number:02}" for number in range(20)
    ]
    assert [item["name"] for item in second["results"]] == ["Org 20"]
