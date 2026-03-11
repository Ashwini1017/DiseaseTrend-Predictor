from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from .forms import SignUpForm
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages

def signup_view(request):
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            # Redirect patients directly to their profile
            if hasattr(user, 'profile') and user.profile.role == "patient":
                messages.info(request, "Welcome! Your profile will be managed by your doctor.")
                return redirect("patients:my_profile")
            return redirect("home")
    else:
        form = SignUpForm()
    return render(request, "accounts/signup.html", {"form": form})

def login_view(request):
    if request.method == "POST":
        form = AuthenticationForm(request=request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            # Redirect based on role
            if hasattr(user, 'profile'):
                if user.profile.role == "patient":
                    return redirect("patients:my_profile")
            return redirect("home")
    else:
        form = AuthenticationForm()
    return render(request, "accounts/login.html", {"form": form})

@login_required
def logout_view(request):
    logout(request)
    return redirect("accounts:login")

@login_required
def profile_view(request):
    """Display user profile and account settings"""
    user = request.user
    # Patients are redirected to their patient profile
    if user.profile.role == "patient":
        return redirect("patients:my_profile")
    
    context = {
        "user": user,
        "profile": user.profile
    }
    return render(request, "accounts/profile.html", context)

def permission_denied(request):
    return render(request, "accounts/permission_denied.html", status=403)
