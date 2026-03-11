#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'disease_trend.settings')
django.setup()

from alerts.models import AlertRule

# Create sample alert rules for disease monitoring
alert_rules = [
    {
        'name': 'COVID-19 Growth Alert',
        'description': 'Alert when COVID-19 cases increase by more than 25%',
        'trigger_type': 'DISEASE_INCREASE',
        'threshold_value': 25.0,
        'disease_name': 'COVID-19',
        'time_window_days': 7,
        'notify_roles': 'admin,doctor',
        'email_alert': True,
        'is_active': True
    },
    {
        'name': 'Malaria Spike Alert',
        'description': 'Alert for sudden spikes in Malaria cases',
        'trigger_type': 'DISEASE_SPIKE',
        'threshold_value': 50.0,
        'disease_name': 'Malaria',
        'time_window_days': 7,
        'notify_roles': 'admin,doctor',
        'email_alert': True,
        'is_active': True
    },
    {
        'name': 'General Disease Growth Alert',
        'description': 'Alert for any disease showing significant growth',
        'trigger_type': 'DISEASE_INCREASE',
        'threshold_value': 30.0,
        'disease_name': None,  # All diseases
        'time_window_days': 7,
        'notify_roles': 'admin,analyst',
        'email_alert': True,
        'is_active': True
    }
]

for rule_data in alert_rules:
    rule, created = AlertRule.objects.get_or_create(
        name=rule_data['name'],
        defaults=rule_data
    )
    if created:
        print(f"✓ Created alert rule: {rule.name}")
    else:
        print(f"⚠ Alert rule already exists: {rule.name}")

print(f"\nTotal alert rules: {AlertRule.objects.count()}")
print("Run: python manage.py check_diseases --verbose")