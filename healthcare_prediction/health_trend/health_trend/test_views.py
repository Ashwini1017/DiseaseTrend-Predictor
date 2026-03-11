#!/usr/bin/env python
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'disease_trend.settings')
django.setup()

from django.test import RequestFactory, Client
from django.contrib.auth.models import User
from django.conf import settings
from analytics.views import dashboard, analytics_view
from patients.views import add_patient
from ml.views import predict_view
from accounts.models import Profile

# Create a test request
factory = RequestFactory()

# Get or create a test doctor user
admin_user, _ = User.objects.get_or_create(username='testadmin')
# ensure test client can use testserver host
settings.ALLOWED_HOSTS = ['*']
if not hasattr(admin_user, 'profile'):
    Profile.objects.create(user=admin_user, role='doctor')
else:
    admin_user.profile.role = 'doctor'
    admin_user.profile.save()

print("=" * 60)
print("Testing Dashboard View...")
print("=" * 60)
try:
    request = factory.get('/analytics/dashboard/')
    request.user = admin_user
    response = dashboard(request)
    print(f"✓ Dashboard: Status {response.status_code}")
except Exception as e:
    print(f"✗ Dashboard Error: {str(e)}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("Testing Predict View (ML)...")
print("=" * 60)
try:
    # we can use the test client to inspect context data
    client = Client()
    client.force_login(admin_user)
    resp = client.get('/ml/predict/')
    print(f"✓ Predict (client): Status {resp.status_code}")
    if hasattr(resp, 'context') and resp.context is not None:
        ctx = resp.context
        print(f"  total_diseases: {ctx.get('total_diseases')}")
        sample = ctx.get('disease_forecasts', [])[:1]
        if sample:
            print(f"  sample forecast keys: {list(sample[0].keys())}")
        # test filtering by disease if available
        if ctx.get('all_diseases'):
            first = ctx['all_diseases'][0]
            resp2 = client.get(f'/ml/predict/?disease={first}')
            print(f"  Filter '{first}' status: {resp2.status_code}")
    else:
        print("  no context available from client response")
except Exception as e:
    print(f"✗ Predict Error: {str(e)}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("Testing Add Patient View...")
print("=" * 60)
try:
    request = factory.get('/patients/add/')
    request.user = admin_user
    response = add_patient(request)
    print(f"✓ Add Patient: Status {response.status_code}")
except Exception as e:
    print(f"✗ Add Patient Error: {str(e)}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("Testing Analytics View...")
print("=" * 60)
try:
    request = factory.get('/analytics/analytics/')
    request.user = admin_user
    response = analytics_view(request)
    print(f"✓ Analytics: Status {response.status_code}")
except Exception as e:
    print(f"✗ Analytics Error: {str(e)}")
    import traceback
    traceback.print_exc()
