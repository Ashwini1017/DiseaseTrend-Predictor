"""
Decorators for role-based access control
"""

from functools import wraps
from django.http import HttpResponseForbidden
from django.shortcuts import redirect
from django.contrib import messages

def role_required(allowed_roles):
    """
    Decorator to check if user has required role
    Usage: @role_required(['admin', 'doctor'])
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.error(request, 'You must be logged in to access this page.')
                return redirect('accounts:login')
            
            try:
                user_role = request.user.profile.role
            except:
                messages.error(request, 'User profile not found.')
                return redirect('accounts:profile')
            
            if user_role not in allowed_roles:
                messages.error(request, f'You need {" or ".join(allowed_roles)} role to access this page.')
                return HttpResponseForbidden('Access Denied')
            
            return view_func(request, *args, **kwargs)
        
        return wrapper
    return decorator


def require_super_admin(view_func):
    """
    Decorator to check if user is superuser
    Usage: @require_super_admin
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_superuser:
            messages.error(request, 'You must be a superuser to access this page.')
            return HttpResponseForbidden('Access Denied')
        
        return view_func(request, *args, **kwargs)
    
    return wrapper


def admin_only(view_func):
    """
    Decorator to restrict access to admins only
    Usage: @admin_only
    """
    return role_required(['admin'])(view_func)


def doctor_or_admin(view_func):
    """
    Decorator for doctor and admin access
    Usage: @doctor_or_admin
    """
    return role_required(['doctor', 'admin'])(view_func)


def analyst_or_admin(view_func):
    """
    Decorator for analyst and admin access
    Usage: @analyst_or_admin
    """
    return role_required(['analyst', 'admin'])(view_func)
