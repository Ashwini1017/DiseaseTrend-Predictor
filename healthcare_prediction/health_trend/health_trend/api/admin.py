from django.contrib import admin
from api.models import APIToken

@admin.register(APIToken)
class APITokenAdmin(admin.ModelAdmin):
    list_display = ['user', 'is_active', 'created_at', 'last_used']
    list_filter = ['is_active', 'created_at']
    search_fields = ['user__username', 'token']
    readonly_fields = ['created_at', 'last_used']
