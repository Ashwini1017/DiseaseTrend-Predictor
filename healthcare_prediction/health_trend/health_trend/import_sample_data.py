#!/usr/bin/env python
import os
import django
import pandas as pd
from decimal import Decimal
from datetime import datetime

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'disease_trend.settings')
django.setup()

from patients.models import Patient, DiseaseRecord

# Read CSV
csv_file = "sample_patient_data.csv"
df = pd.read_csv(csv_file)

print(f"Importing {len(df)} records from {csv_file}...")

# Data cleaning
df = df.dropna(subset=["name", "disease_name"])
df['age'] = pd.to_numeric(df['age'], errors='coerce').fillna(18).astype(int)
df['bmi'] = pd.to_numeric(df['bmi'], errors='coerce').fillna(0.0)
df['diagnosis_date'] = pd.to_datetime(df['diagnosis_date'], errors='coerce').dt.date

# Import records
created_patients = 0
created_records = 0

for idx, row in df.iterrows():
    try:
        # Get or create patient
        patient, patient_created = Patient.objects.get_or_create(
            name=row['name'],
            age=row['age'],
            gender=row['gender'],
            location=row['location'],
            smoking_status=row['smoking_status'],
            bmi=Decimal(str(row['bmi']))
        )
        
        if patient_created:
            created_patients += 1
            print(f"  ✓ Created patient: {patient.name} (age {patient.age})")
        
        # Create disease record
        disease_record = DiseaseRecord.objects.create(
            patient=patient,
            disease_name=row['disease_name'],
            diagnosis_date=row['diagnosis_date'],
            severity=row['severity'],
            visit_type=row['visit_type']
        )
        created_records += 1
        print(f"    └─ Disease: {row['disease_name']} ({row['diagnosis_date']})")
        
    except Exception as e:
        print(f"  ✗ Error importing row {idx}: {str(e)}")

print(f"\n✓ Successfully imported:")
print(f"  - {created_patients} patient records")
print(f"  - {created_records} disease records")
print(f"\nYou can now view predictions at: http://127.0.0.1:8000/ml/predict/")
