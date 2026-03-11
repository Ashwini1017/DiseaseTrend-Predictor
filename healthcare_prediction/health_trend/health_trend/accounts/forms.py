from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Profile

ROLE_CHOICES = [
    ("patient", "Patient"),
    ("doctor", "Doctor"),
    ("analyst", "Analyst"),
    ("admin", "Admin"),
]

class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=True)
    role = forms.ChoiceField(choices=ROLE_CHOICES)

    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2", "role")

    def save(self, commit=True):
        user = super().save(commit=commit)
        role = self.cleaned_data.get("role")
        # Use get_or_create to avoid duplication with signal
        Profile.objects.update_or_create(
            user=user,
            defaults={'role': role}
        )
        return user
