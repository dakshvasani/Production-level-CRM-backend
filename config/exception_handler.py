from rest_framework.views import exception_handler as drf_exception_handler
from rest_framework.response import Response


def custom_exception_handler(exc, context):
    response = drf_exception_handler(exc, context)

    if response is not None:
        # Normalize every error response into a consistent shape the frontend can rely on.
        response.data = {
            "status_code": response.status_code,
            "errors": response.data,
        }
    else:
        # Unhandled exceptions (500s) still return JSON instead of an HTML debug page in prod.
        response = Response(
            {"status_code": 500, "errors": {"detail": "An unexpected error occurred."}},
            status=500,
        )

    return response