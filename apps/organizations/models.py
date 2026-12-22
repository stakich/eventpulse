import uuid

from django.conf import settings
from django.db import models


def cascade_unless_owner(collector, field, sub_objs, using):
    """Refuse to delete a user who owns an organization; else delete memberships."""
    owned = sub_objs.filter(role=MembershipRole.OWNER)
    if owned.exists():
        raise models.ProtectedError(
            "Transfer the ownership before deleting this user.", set(owned)
        )
    models.CASCADE(collector, field, sub_objs, using)


class Organization(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class MembershipRole(models.TextChoices):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    VIEWER = "viewer"


class Membership(models.Model):
    Role = MembershipRole
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=cascade_unless_owner,
        related_name="memberships",
    )
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="memberships"
    )
    role = models.CharField(choices=MembershipRole.choices, max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "organization"],
                name="organizations_membership_unique_user_org",
            ),
            models.UniqueConstraint(
                fields=["organization"],
                condition=models.Q(role=MembershipRole.OWNER),
                name="organizations_membership_one_owner_per_org",
            ),
            models.CheckConstraint(
                condition=models.Q(role__in=MembershipRole.values),
                name="organizations_membership_role_valid",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.user.email}  {self.organization} {self.role}"
