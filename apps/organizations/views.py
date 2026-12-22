from rest_framework import mixins, viewsets

from apps.organizations.models import Organization
from apps.organizations.serializers import OrganizationSerializer
from apps.organizations.services import create_organization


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

        serializer.instance = create_organization(name=company_name, owner=current_user)
