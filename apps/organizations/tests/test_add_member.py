"""Tests for add_member: who may add whom, with which role."""

import threading

import pytest
from django.db import IntegrityError, connection, transaction

from apps.accounts.models import User
from apps.organizations.models import Membership
from apps.organizations.services import (
    AlreadyMember,
    NotAllowed,
    UserNotFound,
    add_member,
    create_organization,
)

Role = Membership.Role


@pytest.fixture
def organization(other_user):
    """An organization owned by ``other_user``."""
    return create_organization(name="BookShop", owner=other_user)


@pytest.fixture
def ivan(db):
    """The person being added."""
    return User.objects.create_user(
        email="ivan@example.com", password="test-password-123"
    )


def join(organization, user, role):
    return Membership.objects.create(organization=organization, user=user, role=role)


@pytest.fixture(params=[Role.OWNER, Role.ADMIN])
def manager(request, organization, user, other_user):
    """Someone who may manage members: once the owner, once an admin."""
    if request.param == Role.OWNER:
        return other_user
    join(organization, user, Role.ADMIN)
    return user


def test_owner_and_admin_can_add_a_member(organization, manager, ivan):
    membership = add_member(
        organization=organization,
        actor=manager,
        email="Ivan@Example.com",
        role=Role.VIEWER,
    )

    assert membership == organization.memberships.get(user=ivan)
    assert membership.role == Role.VIEWER


@pytest.mark.parametrize("email", ["ivan@example.com", "nobody@example.com"])
@pytest.mark.parametrize("actor_role", [Role.MEMBER, Role.VIEWER, None])
def test_others_are_refused_before_the_email_is_looked_up(
    organization, user, ivan, actor_role, email
):
    if actor_role:
        join(organization, user, actor_role)

    with pytest.raises(NotAllowed):
        add_member(organization=organization, actor=user, email=email, role=Role.VIEWER)

    assert not organization.memberships.filter(user=ivan).exists()


def test_role_in_another_organization_does_not_count(organization, user, ivan):
    create_organization(name="My own", owner=user)
    join(organization, user, Role.VIEWER)

    with pytest.raises(NotAllowed):
        add_member(
            organization=organization, actor=user, email=ivan.email, role=Role.VIEWER
        )


def test_nobody_can_add_a_second_owner(organization, manager, ivan):
    with pytest.raises(NotAllowed):
        add_member(
            organization=organization, actor=manager, email=ivan.email, role=Role.OWNER
        )

    assert not organization.memberships.filter(user=ivan).exists()


def test_database_rejects_a_second_owner(organization, ivan):
    with pytest.raises(IntegrityError), transaction.atomic():
        join(organization, ivan, Role.OWNER)


def test_unknown_email_is_reported(organization, other_user):
    with pytest.raises(UserNotFound):
        add_member(
            organization=organization,
            actor=other_user,
            email="nobody@example.com",
            role=Role.VIEWER,
        )


def test_existing_member_is_reported_and_keeps_the_role(organization, other_user, ivan):
    join(organization, ivan, Role.VIEWER)

    with pytest.raises(AlreadyMember):
        add_member(
            organization=organization,
            actor=other_user,
            email=ivan.email,
            role=Role.ADMIN,
        )

    assert organization.memberships.get(user=ivan).role == Role.VIEWER


@pytest.mark.django_db(transaction=True)
def test_adding_the_same_person_twice_at_once_creates_one_membership(
    organization, other_user, ivan
):
    barrier = threading.Barrier(2)
    outcomes = []

    def add():
        barrier.wait()
        try:
            add_member(
                organization=organization,
                actor=other_user,
                email=ivan.email,
                role=Role.VIEWER,
            )
            outcomes.append("added")
        except AlreadyMember:
            outcomes.append("already member")
        finally:
            connection.close()

    threads = [threading.Thread(target=add) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted(outcomes) == ["added", "already member"]
    assert organization.memberships.filter(user=ivan).count() == 1
