#!/usr/bin/env python
import os
import django
from datetime import datetime, timedelta

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'disease_trend.settings')
django.setup()

from patients.models import Patient, DiseaseRecord

# Get a patient
patient = Patient.objects.first()
if not patient:
    print("No patients found. Run create_test_diseases.py first.")
    exit(1)

# Create COVID-19 cases showing rapid increase
today = datetime.now().date()

# Simulate increasing COVID-19 cases over the last 7 days
# Days 7-4: Low cases (previous period)
# Days 3-1: High cases (current period)
covid_cases = [
    (today - timedelta(days=7), 2),  # 7 days ago
    (today - timedelta(days=6), 1),  # 6 days ago
    (today - timedelta(days=5), 3),  # 5 days ago
    (today - timedelta(days=4), 2),  # 4 days ago (end of previous period)
    (today - timedelta(days=3), 8),  # 3 days ago (start of current period)
    (today - timedelta(days=2), 12), # 2 days ago
    (today - timedelta(days=1), 15), # Yesterday
    (today, 10),                     # Today
]

for diagnosis_date, case_count in covid_cases:
    for i in range(case_count):
        DiseaseRecord.objects.create(
            patient=patient,
            disease_name="COVID-19",
            diagnosis_date=diagnosis_date,
            severity="moderate",
            visit_type="OPD"
        )

print("✓ Created COVID-19 growth scenario:")
print("  - Previous period (days 7-4): ~2 cases/day average")
print("  - Current period (days 3-1): ~12 cases/day average")
print("  - Growth rate: ~500%")
print("This should trigger the COVID-19 Growth Alert (25% threshold)")
print("\nRun: python manage.py check_diseases --verbose")