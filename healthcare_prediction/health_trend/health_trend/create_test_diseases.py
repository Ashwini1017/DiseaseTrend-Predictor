#!/usr/bin/env python
import os
import django
from datetime import datetime, timedelta
import random

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'disease_trend.settings')
django.setup()

from patients.models import Patient, DiseaseRecord

# Create some sample patients if they don't exist
if Patient.objects.count() == 0:
    for i in range(5):
        Patient.objects.create(
            name=f"Patient {i+1}",
            age=30 + i * 5,
            gender="M" if i % 2 == 0 else "F",
            phone=f"123456789{i}",
            email=f"patient{i}@example.com",
            location="Test City",
            blood_type="O+",
            smoking_status="no",
            bmi=25.0,
            medical_history="None",
            allergies="None",
            emergency_contact_name=f"Contact {i+1}",
            emergency_contact_phone=f"987654321{i}"
        )

patients = list(Patient.objects.all())
diseases = ["COVID-19", "Influenza", "Malaria", "Dengue", "Diabetes", "Hypertension", "Asthma"]

# Create recent disease records (last 14 days)
today = datetime.now().date()
for i in range(50):
    days_ago = random.randint(0, 13)
    diagnosis_date = today - timedelta(days=days_ago)

    DiseaseRecord.objects.create(
        patient=random.choice(patients),
        disease_name=random.choice(diseases),
        diagnosis_date=diagnosis_date,
        severity=random.choice(["mild", "moderate", "severe"]),
        visit_type=random.choice(["OPD", "IPD"])
    )

print(f"✓ Created 50 recent disease records for testing")
print(f"Total disease records now: {DiseaseRecord.objects.count()}")
print("Run: python manage.py check_diseases --verbose")