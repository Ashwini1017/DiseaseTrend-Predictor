from django.db import models
from django.contrib.auth.models import User

class ReportTemplate(models.Model):
    """Store report templates for PDF/Excel generation"""
    REPORT_TYPES = [
        ('PATIENT_SUMMARY', 'Patient Summary Report'),
        ('EPIDEMIC_REPORT', 'Epidemic Analysis Report'),
        ('RESOURCE_FORECAST', 'Resource Forecast Report'),
        ('DEMOGRAPHIC_ANALYSIS', 'Demographic Analysis Report'),
        ('TREND_ANALYSIS', 'Disease Trend Analysis'),
        ('ALERT_SUMMARY', 'Alert Summary Report'),
    ]

    name = models.CharField(max_length=255)
    report_type = models.CharField(max_length=50, choices=REPORT_TYPES)
    description = models.TextField(blank=True)
    template_content = models.JSONField(default=dict)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_default = models.BooleanField(default=False)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Report Template"
        verbose_name_plural = "Report Templates"


class GeneratedReport(models.Model):
    """Track generated reports"""
    FORMAT_CHOICES = [
        ('PDF', 'PDF'),
        ('EXCEL', 'Excel'),
        ('CSV', 'CSV'),
    ]

    STATUS_CHOICES = [
        ('GENERATING', 'Generating'),
        ('READY', 'Ready for Download'),
        ('EXPIRED', 'Expired'),
        ('ERROR', 'Error'),
    ]

    template = models.ForeignKey(ReportTemplate, on_delete=models.CASCADE)
    generated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    format = models.CharField(max_length=10, choices=FORMAT_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='GENERATING')
    file_path = models.CharField(max_length=255, blank=True)
    file_size = models.IntegerField(default=0)  # in bytes
    generated_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    download_count = models.IntegerField(default=0)
    error_message = models.TextField(blank=True)

    def __str__(self):
        return f"{self.template.name} ({self.format})"

    class Meta:
        verbose_name = "Generated Report"
        verbose_name_plural = "Generated Reports"
        ordering = ['-generated_at']
