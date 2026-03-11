#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'disease_trend.settings')
django.setup()

from django.contrib.auth.models import User
from patients.models import Patient
from accounts.models import Profile

# Test my_profile view logic
user = User.objects.get(username='appu')  # patient user
print(f"Testing my_profile view for user: {user.username}")
print(f"  Has profile: {hasattr(user, 'profile')}")
print(f"  Role: {user.profile.role}")

# Check if patient record exists
patient = Patient.objects.filter(email=user.email).first()
print(f"  Patient record found: {patient is not None}")
if patient:
    print(f"    Patient name: {patient.name}")
    print(f"    Patient email: {patient.email}")
    print(f"    Patient phone: {patient.phone}")
    print(f"    Patient age: {patient.age}")
    print(f"    Patient gender: {patient.gender}")
    print(f"    Disease records: {patient.disease_records.count()}")
