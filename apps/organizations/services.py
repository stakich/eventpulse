"""Business logic for organizations."""

from django.db import IntegrityError, transaction

from apps.accounts.models import User
from apps.organizations.models import Membership, Organization

# Whom each role may add, change and remove. Nobody manages the owner this way.
MANAGEABLE_ROLES = {
    Membership.Role.OWNER: {
        Membership.Role.ADMIN,
        Membership.Role.MEMBER,
        Membership.Role.VIEWER,
    },
    Membership.Role.ADMIN: {Membership.Role.MEMBER, Membership.Role.VIEWER},
}


def create_organization(*, name: str, owner) -> Organization:
    with transaction.atomic():
        organization = Organization.objects.create(name=name)
        Membership.objects.create(
            organization=organization, user=owner, role=Membership.Role.OWNER
        )
    return organization


class NotAllowed(Exception):
    """The acting user may not do this in the organization."""


class UserNotFound(Exception):
    """No user has this email address."""


class AlreadyMember(Exception):
    """The user already belongs to the organization."""


class MembershipNotFound(Exception):
    """The organization has no such membership."""


class WrongPassword(Exception):
    """The password given to confirm the action is wrong."""


class CannotBecomeOwner(Exception):
    """The member already is the owner or has a deactivated account."""


def add_member(*, organization, actor, email: str, role: str) -> Membership:
    """Add an existing user to the organization on behalf of ``actor``."""
    _require_can_manage(organization, actor, role)

    user = User.objects.filter(email=email.lower()).first()
    if user is None:
        raise UserNotFound()

    try:
        with transaction.atomic():
            return Membership.objects.create(
                organization=organization, user=user, role=role
            )
    except IntegrityError as exc:
        raise AlreadyMember() from exc


def change_role(*, organization, actor, membership_id: int, role: str) -> Membership:
    """Change a member's role; ownership only moves with transfer_ownership."""
    with transaction.atomic():
        _lock(organization)
        membership = _get_membership(organization, membership_id)
        _require_can_manage(organization, actor, membership.role, role)

        membership.role = role
        membership.save(update_fields=["role"])
    return membership


def remove_member(*, organization, actor, membership_id: int) -> None:
    """Remove a member. Members and viewers may also remove themselves (leave)."""
    with transaction.atomic():
        _lock(organization)
        membership = _get_membership(organization, membership_id)
        is_leaving = membership.user == actor and membership.role in (
            Membership.Role.MEMBER,
            Membership.Role.VIEWER,
        )
        if not is_leaving:
            _require_can_manage(organization, actor, membership.role)

        membership.delete()


def transfer_ownership(
    *, organization, actor, membership_id: int, password: str
) -> Membership:
    """Make another member the owner; the current owner becomes an admin.

    The owner confirms with their password, because they cannot undo this.
    """
    with transaction.atomic():
        _lock(organization)
        old_owner = organization.memberships.filter(
            user=actor, role=Membership.Role.OWNER
        ).first()
        if old_owner is None:
            raise NotAllowed()
        if not actor.check_password(password):
            raise WrongPassword()
        new_owner = _get_membership(organization, membership_id)
        if new_owner == old_owner or not new_owner.user.is_active:
            raise CannotBecomeOwner()

        # Demote first: the database never allows two owners, even for a moment.
        old_owner.role = Membership.Role.ADMIN
        old_owner.save(update_fields=["role"])
        new_owner.role = Membership.Role.OWNER
        new_owner.save(update_fields=["role"])
    return new_owner


def _lock(organization) -> None:
    """Make role changes in one organization wait for each other.

    Without it a member could be removed or demoted while becoming the owner,
    which would leave the organization without one.
    """
    Organization.objects.select_for_update().get(pk=organization.pk)


def _require_can_manage(organization, actor, *roles) -> None:
    """Refuse unless the actor may manage members with all of these roles."""
    actor_membership = organization.memberships.filter(user=actor).first()
    if actor_membership is None:
        raise NotAllowed()

    allowed_roles = MANAGEABLE_ROLES.get(actor_membership.role, set())
    for role in roles:
        if role not in allowed_roles:
            raise NotAllowed()


def _get_membership(organization, membership_id: int) -> Membership:
    """Find a membership inside this organization only."""
    membership = organization.memberships.filter(pk=membership_id).first()
    if membership is None:
        raise MembershipNotFound()
    return membership
