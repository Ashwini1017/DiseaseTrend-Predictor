from django.db import models
from patients.models import Patient
import json

class RiskScore(models.Model):
    """Store individual patient risk scores (0-100)"""
    patient = models.OneToOneField(Patient, on_delete=models.CASCADE, related_name='risk_score')
    risk_score = models.IntegerField(default=0)  # 0-100
    risk_level = models.CharField(
        max_length=20,
        choices=[('LOW', 'Low'), ('MEDIUM', 'Medium'), ('HIGH', 'High'), ('CRITICAL', 'Critical')],
        default='LOW'
    )
    risk_factors = models.JSONField(default=dict)  # Store individual risk factors
    last_updated = models.DateTimeField(auto_now=True)
    updated_by = models.CharField(max_length=100, default='system')

    def __str__(self):
        return f"Risk Score for {self.patient.name}: {self.risk_score}%"

    class Meta:
        verbose_name = "Patient Risk Score"
        verbose_name_plural = "Patient Risk Scores"


class AuditLog(models.Model):
    """Track all changes to patient records (Security & Compliance)"""
    ACTION_CHOICES = [
        ('CREATE', 'Create'),
        ('UPDATE', 'Update'),
        ('DELETE', 'Delete'),
        ('VIEW', 'View'),
    ]
    
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='audit_logs')
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    changed_by = models.CharField(max_length=100)
    timestamp = models.DateTimeField(auto_now_add=True)
    old_values = models.JSONField(default=dict)
    new_values = models.JSONField(default=dict)
    ip_address = models.CharField(max_length=45, blank=True, null=True)
    user_agent = models.TextField(blank=True)

    def __str__(self):
        return f"{self.action} - {self.patient.name} by {self.changed_by}"

    class Meta:
        verbose_name = "Audit Log"
        verbose_name_plural = "Audit Logs"
        ordering = ['-timestamp']


class AnomalyDetection(models.Model):
    """Store detected anomalies in case patterns"""
    STATUS_CHOICES = [
        ('DETECTED', 'Detected'),
        ('INVESTIGATING', 'Investigating'),
        ('CONFIRMED', 'Confirmed'),
        ('FALSE_ALARM', 'False Alarm'),
        ('RESOLVED', 'Resolved'),
    ]
    
    disease_name = models.CharField(max_length=100)
    location = models.CharField(max_length=255)
    detection_date = models.DateTimeField(auto_now_add=True)
    anomaly_score = models.FloatField()  # 0-1 score
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='DETECTED')
    description = models.TextField()
    investigation_notes = models.TextField(blank=True)
    severity = models.CharField(
        max_length=20,
        choices=[('LOW', 'Low'), ('MEDIUM', 'Medium'), ('HIGH', 'High'), ('CRITICAL', 'Critical')],
        default='MEDIUM'
    )

    def __str__(self):
        return f"Anomaly: {self.disease_name} in {self.location}"

    class Meta:
        verbose_name = "Anomaly Detection"
        verbose_name_plural = "Anomaly Detections"
        ordering = ['-detection_date']


class ModelVersion(models.Model):
    """Track different versions of trained ML models"""
    name = models.CharField(max_length=255)  # e.g., "risk_scoring_v1"
    model_type = models.CharField(
        max_length=50,
        choices=[
            ('RISK_SCORE', 'Risk Scoring'),
            ('ANOMALY', 'Anomaly Detection'),
            ('SYMPTOM_PREDICTION', 'Symptom Prediction'),
            ('FORECAST', 'Disease Forecast'),
        ]
    )
    version = models.CharField(max_length=50)
    accuracy = models.FloatField(null=True, blank=True)
    precision = models.FloatField(null=True, blank=True)
    recall = models.FloatField(null=True, blank=True)
    f1_score = models.FloatField(null=True, blank=True)
    training_date = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=False)
    model_path = models.CharField(max_length=255)  # Path to saved model file
    training_data_size = models.IntegerField()
    hyperparameters = models.JSONField(default=dict)

    def __str__(self):
        return f"{self.name} (v{self.version})"

    class Meta:
        verbose_name = "Model Version"
        verbose_name_plural = "Model Versions"
        ordering = ['-training_date']


class Consent(models.Model):
    """Manage patient data sharing consent"""
    patient = models.OneToOneField(Patient, on_delete=models.CASCADE, related_name='consent')
    data_sharing_approved = models.BooleanField(default=False)
    research_approved = models.BooleanField(default=False)
    notification_approved = models.BooleanField(default=True)
    consent_date = models.DateTimeField(auto_now_add=True)
    consent_version = models.CharField(max_length=50, default="1.0")
    consent_expiry = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Consent for {self.patient.name}"

    class Meta:
        verbose_name = "Patient Consent"
        verbose_name_plural = "Patient Consents"
