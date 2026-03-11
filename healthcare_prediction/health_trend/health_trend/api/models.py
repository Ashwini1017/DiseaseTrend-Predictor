# API models are handled by existing apps - this is for API management
from django.db import models
from django.contrib.auth.models import User

class APIToken(models.Model):
    """Store API tokens for mobile/external integrations"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='api_token')
    token = models.CharField(max_length=255, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"API Token for {self.user.username}"

    class Meta:
        verbose_name = "API Token"
        verbose_name_plural = "API Tokens"
