from functools import wraps

from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect


def role_required(*roles):
    """Only let logged-in users with one of these roles into a view ("worker", "employer", "admin")."""

    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            allowed = request.user.role in roles or ("admin" in roles and request.user.is_platform_admin)
            if not allowed:
                messages.error(request, "That page is not available for your account type.")
                return redirect("accounts:dashboard")
            return view(request, *args, **kwargs)

        return wrapper

    return decorator


worker_required = role_required("worker")
employer_required = role_required("employer")
admin_required = role_required("admin")
