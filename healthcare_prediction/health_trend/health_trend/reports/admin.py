from django.contrib import admin
from reports.models import ReportTemplate, GeneratedReport

@admin.register(ReportTemplate)
class ReportTemplateAdmin(admin.ModelAdmin):
    list_display = ['name', 'report_type', 'created_by', 'is_default']
    list_filter = ['report_type', 'is_default', 'created_at']
    search_fields = ['name']


@admin.register(GeneratedReport)
class GeneratedReportAdmin(admin.ModelAdmin):
    list_display = ['template', 'generated_by', 'format', 'status', 'generated_at']
    list_filter = ['format', 'status', 'generated_at']
    search_fields = ['template__name', 'generated_by__username']
    readonly_fields = ['generated_at', 'expires_at']
    
    def has_add_permission(self, request):
        return False
