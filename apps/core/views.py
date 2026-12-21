"""Health check endpoints for monitoring, load balancers and orchestrators.

These are plain Django views rather than DRF views on purpose: they must stay
public, fast and independent of the API's authentication and content
negotiation defaults. Responses never include error details; those go to logs.
"""

import logging

from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

logger = logging.getLogger(__name__)


@never_cache
@require_safe
def liveness(request):
    """Report that the process is running. Deliberately checks no dependencies."""
    return JsonResponse({"status": "ok"})


@never_cache
@require_safe
def readiness(request):
    """Report whether the application can serve traffic right now."""
    database_ok = _database_is_available()
    return JsonResponse(
        {
            "status": "ok" if database_ok else "unavailable",
            "checks": {"database": "ok" if database_ok else "unavailable"},
        },
        status=200 if database_ok else 503,
    )


def _database_is_available() -> bool:
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        logger.exception("Readiness check failed: database is unavailable.")
        return False
    return True
