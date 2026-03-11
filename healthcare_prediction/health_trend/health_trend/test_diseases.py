#!/usr/bin/env python
import os
import django
from collections import Counter

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'disease_trend.settings')
django.setup()

from patients.models import DiseaseRecord

# Get disease statistics
records = DiseaseRecord.objects.all()
print(f"Total disease records: {records.count()}\n")

# Group by disease name
disease_counts = {}
for record in records:
    if record.disease_name not in disease_counts:
        disease_counts[record.disease_name] = []
    disease_counts[record.disease_name].append(record)

# Display stats
print(f"{'Disease Name':<20} {'Cases':<8} {'Latest Date':<15} {'Severity'}")
print("=" * 60)

sorted_diseases = sorted(disease_counts.items(), key=lambda x: len(x[1]), reverse=True)

for disease, records_list in sorted_diseases:
    latest = max([r.diagnosis_date for r in records_list])
    severities = Counter([r.severity for r in records_list])
    severity_str = ", ".join([f"{s}({c})" for s, c in severities.most_common()])
    print(f"{disease:<20} {len(records_list):<8} {str(latest):<15} {severity_str}")

print("\n✓ Ready for disease trend prediction at: http://127.0.0.1:8000/ml/predict/")
