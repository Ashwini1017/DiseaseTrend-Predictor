import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'disease_trend.settings')
django.setup()

from django.contrib.auth.models import User
from accounts.models import Profile

# Create superuser if doesn't exist
if not User.objects.filter(username='admin').exists():
    user = User.objects.create_superuser(
        username='admin',
        email='admin@example.com',
        password='admin123'
    )
    # Create profile
    Profile.objects.get_or_create(user=user, defaults={'role': 'admin'})
    print("✓ Superuser 'admin' created successfully!")
    print("  Username: admin")
    print("  Password: admin123")
else:
    user = User.objects.get(username='admin')
    user.set_password('admin123')
    user.save()
    print("✓ Superuser 'admin' password updated!")
    print("  Username: admin")
    print("  Password: admin123")
