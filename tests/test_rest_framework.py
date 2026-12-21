"""Verify the project-wide Django REST Framework access defaults.

The view below sets no authentication or permission classes, so it behaves
exactly like any future view that relies on the defaults in
settings.REST_FRAMEWORK. It exists only for these tests.
"""

import pytest
from django.urls import path
from rest_framework.response import Response
from rest_framework.views import APIView

pytestmark = pytest.mark.urls(__name__)


class EchoView(APIView):
    def get(self, request):
        return Response({"email": request.user.email})


urlpatterns = [
    path("echo/", EchoView.as_view()),
]


def test_anonymous_request_is_rejected_by_default(api_client):
    response = api_client.get("/echo/")

    # SessionAuthentication cannot send a WWW-Authenticate header, so DRF
    # answers 403 instead of 401 for anonymous requests.
    assert response.status_code == 403
    assert response.json() == {
        "detail": "Authentication credentials were not provided."
    }


def test_authenticated_request_is_allowed(api_client, user):
    api_client.force_authenticate(user=user)

    response = api_client.get("/echo/")

    assert response.status_code == 200
    assert response["Content-Type"] == "application/json"
    assert response.json() == {"email": "user@example.com"}
