#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'disease_trend.settings')
django.setup()

from django.contrib.auth.models import User
from patients.models import Patient
from accounts.models import Profile

users = User.objects.all()
print(f"Total users: {users.count()}")
for u in users[:5]:
    profile = Profile.objects.filter(user=u).first()
    patient = Patient.objects.filter(email=u.email).first()
    role = profile.role if profile else "NO PROFILE"
    has_patient = "YES" if patient else "NO"
    print(f"  User: {u.username}, Role: {role}, Patient: {has_patient}")
