#!/usr/bin/env python
"""Script to add doctors with all specializations."""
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
    ('dr_general', 'General Physician', 'James', 'Wilson'),
    ('dr_cardio', 'Cardiology', 'Robert', 'Brown'),
    ('dr_diabetes', 'Diabetes Specialist', 'Sarah', 'Johnson'),
    ('dr_malaria', 'Malaria Specialist', 'Emily', 'Davis'),
    ('dr_dental', 'Dental Specialist', 'Michael', 'Miller'),
]

for username, spec, first, last in specializations:
    user, created = User.objects.get_or_create(
        username=username,
        defaults={
            'email': f'{username}@example.com',
            'first_name': first,
            'last_name': last
        }
    )
    if created:
        user.set_password('doctor123')
        user.save()
        print(f'Created: {username} ({spec})')
    else:
        print(f'Exists: {username}')
    
    profile, _ = Profile.objects.get_or_create(
        user=user,
        defaults={
            'role': 'doctor',
            'specialization': spec,
            'hospital': hospital
        }
    )
    if profile.specialization != spec:
        profile.specialization = spec
        profile.hospital = hospital
        profile.save()
        print(f'  Updated specialization to: {spec}')

print('\nAll doctors created successfully!')
print('Doctors available:')
for p in Profile.objects.filter(role='doctor'):
    print(f'  - {p.user.username}: {p.specialization}')
