from django.urls import path
from rest_framework.routers import SimpleRouter

from apps.organizations.views import MembershipViewSet, OrganizationViewSet

router = SimpleRouter()
router.register("organizations", OrganizationViewSet, basename="organization")

urlpatterns = [
    *router.urls,
    path(
        "organizations/<uuid:organization_id>/members/",
        MembershipViewSet.as_view({"get": "list", "post": "create"}),
        name="member-list",
    ),
    path(
        "organizations/<uuid:organization_id>/members/<int:pk>/",
        MembershipViewSet.as_view({"patch": "partial_update", "delete": "destroy"}),
        name="member-detail",
    ),
    path(
        "organizations/<uuid:organization_id>/members/<int:pk>/transfer-ownership/",
        MembershipViewSet.as_view({"post": "transfer_ownership"}),
        name="member-transfer-ownership",
    ),
]
