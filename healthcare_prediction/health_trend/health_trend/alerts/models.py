from django.db import models
from django.contrib.auth.models import User

class Notification(models.Model):
    """Alert & Notification system"""
    NOTIFICATION_TYPES = [
        ('info', 'Info'),
        ('warning', 'Warning'),
        ('critical', 'Critical'),
        ('success', 'Success'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=255)
    message = models.TextField()
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES, default='info')
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
    action_url = models.URLField(blank=True, null=True, help_text="URL to redirect when notification is clicked")
    expires_at = models.DateTimeField(blank=True, null=True, help_text="When notification expires")

    def __str__(self):
        return f"{self.notification_type} - {self.title}"

    class Meta:
        verbose_name = "Notification"
        verbose_name_plural = "Notifications"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['is_read', 'user']),
        ]

class AlertRule(models.Model):
    """Define rules for automatic alerts"""
    TRIGGER_TYPES = [
        ('RISK_THRESHOLD', 'Risk Score Threshold'),
        ('CASE_COUNT', 'Case Count Threshold'),
        ('GROWTH_RATE', 'Growth Rate Threshold'),
        ('ANOMALY_SCORE', 'Anomaly Score Threshold'),
        ('HOSPITAL_CAPACITY', 'Hospital Capacity Alert'),
        ('RESOURCE_LOW', 'Resource Low Alert'),
        ('DISEASE_INCREASE', 'Disease Case Increase'),
        ('DISEASE_SPIKE', 'Disease Spike Alert'),
    ]

    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    trigger_type = models.CharField(max_length=30, choices=TRIGGER_TYPES)
    threshold_value = models.FloatField(help_text="Threshold value (percentage for growth, count for cases)")
    disease_name = models.CharField(max_length=200, blank=True, null=True, help_text="Specific disease name for disease alerts")
    time_window_days = models.IntegerField(default=7, help_text="Time window in days for trend analysis")
    is_active = models.BooleanField(default=True)
    notify_roles = models.CharField(
        max_length=255,
        default='admin,doctor',
        help_text="Comma-separated roles: admin,doctor,analyst,patient"
    )
    email_alert = models.BooleanField(default=True, help_text="Send email alerts")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} (Threshold: {self.threshold_value})"

class NotificationSettings(models.Model):
    """User notification preferences"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='notification_settings')
    email_notifications = models.BooleanField(default=True)
    browser_notifications = models.BooleanField(default=True)
    appointment_reminders = models.BooleanField(default=True)
    disease_alerts = models.BooleanField(default=True)
    system_updates = models.BooleanField(default=False)
    quiet_hours_start = models.TimeField(blank=True, null=True)
    quiet_hours_end = models.TimeField(blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} notification settings"

    class Meta:
        verbose_name = "Alert Rule"
        verbose_name_plural = "Alert Rules"


class ResourceAllocation(models.Model):
    """Smart resource allocation predictor"""
    RESOURCE_TYPES = [
        ('BEDS', 'Hospital Beds'),
        ('DOCTORS', 'Doctors'),
        ('TESTS', 'Test Kits'),
        ('VACCINES', 'Vaccines'),
        ('MEDICATIONS', 'Medications'),
    ]

    location = models.CharField(max_length=255)
    resource_type = models.CharField(max_length=30, choices=RESOURCE_TYPES)
    current_available = models.IntegerField(default=0)
    predicted_required = models.IntegerField(default=0)
    forecast_date = models.DateTimeField()
    confidence_level = models.FloatField()  # 0-1
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.resource_type} at {self.location}"

    class Meta:
        verbose_name = "Resource Allocation"
        verbose_name_plural = "Resource Allocations"
