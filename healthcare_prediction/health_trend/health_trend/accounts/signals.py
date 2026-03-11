from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import Profile

@receiver(post_save, sender=User)
def create_or_update_profile(sender, instance, created, **kwargs):
    """Create or update profile when user is created"""
    if created:
        # Only create if profile doesn't exist
        Profile.objects.get_or_create(user=instance, defaults={'role': 'patient'})
    else:
        # For existing users, ensure profile exists
        if not Profile.objects.filter(user=instance).exists():
            Profile.objects.create(user=instance, role='patient')
