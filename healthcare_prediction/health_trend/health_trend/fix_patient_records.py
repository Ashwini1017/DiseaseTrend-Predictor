#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'disease_trend.settings')
django.setup()

from patients.models import Patient

# Fix all patient records with age 0
patients_with_zero_age = Patient.objects.filter(age=0)
print(f"Found {patients_with_zero_age.count()} patients with age=0")

for patient in patients_with_zero_age:
    print(f"  Fixing: {patient.name} (ID: {patient.id}), age {patient.age} -> 18")
    patient.age = 18
    patient.save()

print("✓ All age=0 records updated to age=18")

# Also verify all other default fields are set correctly
all_patients = Patient.objects.all()
for patient in all_patients:
    if not patient.location or patient.location.strip() == "":
        patient.location = "Unknown"
        patient.save()
    if patient.phone is None:
        patient.phone = ""
        patient.save()

print(f"✓ All {all_patients.count()} patient records verified and fixed")
