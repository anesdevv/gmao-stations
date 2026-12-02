from functools import wraps

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect

from .models import User


def role_required(*allowed_roles: str):
    """Restrict view access to allowed_roles; ADMIN/superuser has full access."""

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect(f"{settings.LOGIN_URL}?next={request.path}")
            if request.user.is_admin_user:
                return view_func(request, *args, **kwargs)
            if request.user.role not in allowed_roles:
                raise PermissionDenied("Vous n'avez pas accès à cet espace.")
            if request.user.role == User.Role.STATION and not request.user.station_id:
                raise PermissionDenied("Aucune station n'est rattachée à votre compte.")
            return view_func(request, *args, **kwargs)

        return _wrapped_view

    return decorator
