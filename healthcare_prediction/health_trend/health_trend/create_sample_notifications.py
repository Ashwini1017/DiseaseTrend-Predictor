import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'disease_trend.settings')
django.setup()

from django.contrib.auth.models import User
from alerts.models import Notification

# Get admin user
admin_user = User.objects.get(username='admin')

# Create sample notifications
notifications_data = [
    {
        'title': 'High Diabetes Cases Detected',
        'message': 'There has been a significant increase in diabetes cases in your area. Please review the analytics dashboard.',
        'notification_type': 'alert',
        'action_url': '/analytics/disease_records/',
    },
    {
        'title': 'Patient Risk Assessment Updated',
        'message': 'New risk assessment data is available. Check the risk analysis page for detailed insights.',
        'notification_type': 'info',
        'action_url': '/analytics/risk_analysis/',
    },
    {
        'title': 'System Maintenance Scheduled',
        'message': 'The system will undergo maintenance tonight from 2 AM to 4 AM. Some features may be temporarily unavailable.',
        'notification_type': 'warning',
        'action_url': None,
    },
    {
        'title': 'New Patient Records Added',
        'message': '20 new patient records have been successfully imported into the system.',
        'notification_type': 'success',
        'action_url': '/patients/',
    },
    {
        'title': 'COVID-19 Trend Analysis',
        'message': 'COVID-19 cases are showing a declining trend. View the detailed analysis.',
        'notification_type': 'info',
        'action_url': '/analytics/disease_records/',
    },
]

for data in notifications_data:
    notification = Notification.objects.create(
        user=admin_user,
        title=data['title'],
        message=data['message'],
        notification_type=data['notification_type'],
        action_url=data['action_url'],
        is_read=False
    )
    print(f"✓ Created notification: {notification.title}")

print(f"\n✓ Successfully created {len(notifications_data)} sample notifications for user 'admin'")