from django.shortcuts import redirect
from functools import wraps
from django.contrib.auth.decorators import login_required

def role_required(allowed_roles=()):
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped(request, *args, **kwargs):
            profile = getattr(request.user, "profile", None)
            if profile and profile.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            return redirect("accounts:permission_denied")
        return _wrapped
    return decorator
