#!/usr/bin/env python
"""Script to update doctors with all specializations."""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'disease_trend.settings')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
django.setup()

from django.contrib.auth.models import User
from accounts.models import Profile
from patients.models import Hospital

# Get a hospital
hospital = Hospital.objects.first()

specializations = [
    ('dr_general', 'General Physician'),
    ('dr_cardio', 'Cardiology'),
    ('dr_diabetes', 'Diabetes Specialist'),
    ('dr_malaria', 'Malaria Specialist'),
    ('dr_dental', 'Dental Specialist'),
]

for username, spec in specializations:
    try:
        user = User.objects.get(username=username)
        profile, created = Profile.objects.get_or_create(
            user=user,
            defaults={
                'role': 'doctor',
                'specialization': spec,
                'hospital': hospital
            }
        )
        # If profile exists but has different specialization, update it
        if not created:
            profile.specialization = spec
            profile.hospital = hospital
            profile.role = 'doctor'
            profile.save()
        print(f'Updated: {username} -> {spec}')
    except User.DoesNotExist:
        print(f'User not found: {username}')

print('\nAll doctors updated successfully!')
print('\nDoctors available:')
for p in Profile.objects.filter(role='doctor'):
    print(f'  - {p.user.username}: {p.specialization}')
