import os
import django
import requests
from django.contrib.auth import authenticate

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'disease_trend.settings')
django.setup()

# Test the API endpoints
def test_api():
    # First, let's authenticate
    from django.test import Client
    client = Client()

    # Login as admin
    login_success = client.login(username='admin', password='admin123')
    print(f"Login successful: {login_success}")

    if login_success:
        # Test getting notifications
        response = client.get('/alerts/api/notifications/')
        print(f"Get notifications status: {response.status_code}")
        data = response.json()
        print(f"Unread count: {data['unread_count']}")

        # Get notification IDs for bulk operations
        if data['notifications']:
            notification_ids = [n['id'] for n in data['notifications'][:3]]  # Test with first 3
            print(f"Testing bulk operations with IDs: {notification_ids}")

            # Test bulk mark read
            response = client.post('/alerts/api/notifications/bulk-mark-read/',
                                 data={'notification_ids': notification_ids},
                                 content_type='application/json')
            print(f"Bulk mark read status: {response.status_code}")
            print(f"Response: {response.json()}")

            # Test bulk delete
            response = client.post('/alerts/api/notifications/bulk-delete/',
                                 data={'notification_ids': notification_ids},
                                 content_type='application/json')
            print(f"Bulk delete status: {response.status_code}")
            print(f"Response: {response.json()}")

            # Check final count
            response = client.get('/alerts/api/notifications/')
            final_data = response.json()
            print(f"Final unread count: {final_data['unread_count']}")
        else:
            print("No notifications found to test with")
    else:
        print("Login failed")

if __name__ == '__main__':
    test_api()