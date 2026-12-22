"""API for organizations and their members."""

from rest_framework import mixins, status, viewsets
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response

from apps.organizations import services
from apps.organizations.models import Organization
from apps.organizations.serializers import (
    AddMemberSerializer,
    ChangeRoleSerializer,
    MembershipSerializer,
    OrganizationSerializer,
    TransferOwnershipSerializer,
)


class OrganizationViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = OrganizationSerializer

    def get_queryset(self):
        queryset = Organization.objects.filter(
            memberships__user=self.request.user
        ).order_by("name", "id")

        return queryset

    def perform_create(self, serializer):
        company_name = serializer.validated_data["name"]
        current_user = self.request.user

        serializer.instance = services.create_organization(
            name=company_name, owner=current_user
        )


class MembershipViewSet(viewsets.GenericViewSet):
    serializer_class = MembershipSerializer

    def get_organization(self):
        return get_object_or_404(
            Organization,
            pk=self.kwargs["organization_id"],
            memberships__user=self.request.user,
        )

    def handle_exception(self, exc):
        """Translate business errors into HTTP errors."""
        if isinstance(exc, services.NotAllowed):
            exc = PermissionDenied()
        elif isinstance(exc, services.MembershipNotFound):
            exc = NotFound()
        elif isinstance(exc, services.UserNotFound):
            exc = ValidationError({"email": ["No user with this email."]})
        elif isinstance(exc, services.AlreadyMember):
            exc = ValidationError({"email": ["This user is already a member."]})
        elif isinstance(exc, services.WrongPassword):
            exc = ValidationError({"password": ["Wrong password."]})
        elif isinstance(exc, services.CannotBecomeOwner):
            exc = ValidationError({"detail": "This member cannot become the owner."})
        return super().handle_exception(exc)

    def list(self, request, organization_id):
        members = self.get_organization().memberships.select_related("user")
        page = self.paginate_queryset(members.order_by("user__email"))
        return self.get_paginated_response(self.get_serializer(page, many=True).data)

    def create(self, request, organization_id):
        organization = self.get_organization()
        serializer = AddMemberSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        membership = services.add_member(
            organization=organization, actor=request.user, **serializer.validated_data
        )
        return Response(
            self.get_serializer(membership).data, status=status.HTTP_201_CREATED
        )

    def partial_update(self, request, organization_id, pk):
        organization = self.get_organization()
        serializer = ChangeRoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        membership = services.change_role(
            organization=organization,
            actor=request.user,
            membership_id=pk,
            **serializer.validated_data,
        )
        return Response(self.get_serializer(membership).data)

    def destroy(self, request, organization_id, pk):
        services.remove_member(
            organization=self.get_organization(), actor=request.user, membership_id=pk
        )
        return Response(status=status.HTTP_204_NO_CONTENT)

    def transfer_ownership(self, request, organization_id, pk):
        organization = self.get_organization()
        serializer = TransferOwnershipSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        membership = services.transfer_ownership(
            organization=organization,
            actor=request.user,
            membership_id=pk,
            **serializer.validated_data,
        )
        return Response(self.get_serializer(membership).data)
