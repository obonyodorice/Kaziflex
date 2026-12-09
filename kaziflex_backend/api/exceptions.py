from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler


def kaziflex_exception_handler(exc, context):
    if isinstance(exc, DjangoValidationError):
        return Response({"detail": exc.messages[0] if exc.messages else "Invalid request."}, status=400)
    return exception_handler(exc, context)
