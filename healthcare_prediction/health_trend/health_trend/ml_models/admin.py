from django.contrib import admin
from ml_models.models import RiskScore, AuditLog, AnomalyDetection, ModelVersion, Consent
from django.utils.html import format_html
from django.db.models import Count

@admin.register(RiskScore)
class RiskScoreAdmin(admin.ModelAdmin):
    list_display = ['patient', 'risk_score', 'risk_level_color', 'last_updated']
    list_filter = ['risk_level', 'last_updated']
    search_fields = ['patient__name']
    readonly_fields = ['last_updated']
    
    def risk_level_color(self, obj):
        colors = {
            'LOW': '#28a745',
            'MEDIUM': '#ffc107',
            'HIGH': '#fd7e14',
            'CRITICAL': '#dc3545'
        }
        color = colors.get(obj.risk_level, '#000')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.risk_level
        )
    risk_level_color.short_description = 'Risk Level'


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ['patient', 'action', 'changed_by', 'timestamp']
    list_filter = ['action', 'timestamp']
    search_fields = ['patient__name', 'changed_by']
    readonly_fields = ['timestamp', 'patient', 'action', 'changed_by', 'old_values', 'new_values']
    
    def has_add_permission(self, request):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


@admin.register(AnomalyDetection)
class AnomalyDetectionAdmin(admin.ModelAdmin):
    list_display = ['disease_name', 'location', 'severity_color', 'status', 'detection_date']
    list_filter = ['status', 'severity', 'detection_date']
    search_fields = ['disease_name', 'location']
    
    fieldsets = (
        ('Detection Info', {
            'fields': ('disease_name', 'location', 'detection_date', 'anomaly_score', 'severity')
        }),
        ('Status', {
            'fields': ('status', 'description', 'investigation_notes')
        }),
    )
    
    def severity_color(self, obj):
        colors = {
            'LOW': '#28a745',
            'MEDIUM': '#ffc107',
            'HIGH': '#fd7e14',
            'CRITICAL': '#dc3545'
        }
        color = colors.get(obj.severity, '#000')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.severity
        )
    severity_color.short_description = 'Severity'


@admin.register(ModelVersion)
class ModelVersionAdmin(admin.ModelAdmin):
    list_display = ['name', 'model_type', 'version', 'f1_score', 'is_active', 'training_date']
    list_filter = ['model_type', 'is_active', 'training_date']
    search_fields = ['name']
    readonly_fields = ['training_date']


@admin.register(Consent)
class ConsentAdmin(admin.ModelAdmin):
    list_display = ['patient', 'data_sharing_approved', 'research_approved', 'consent_date']
    list_filter = ['data_sharing_approved', 'research_approved', 'consent_date']
    search_fields = ['patient__name']
