from django.contrib import admin
from alerts.models import Notification, AlertRule, NotificationSettings
from django.utils.html import format_html
from django.contrib import messages

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['title', 'user', 'notification_type_color', 'is_read', 'created_at']
    list_filter = ['notification_type', 'is_read', 'created_at']
    search_fields = ['title', 'user__username', 'message']
    readonly_fields = ['created_at']
    actions = ['mark_as_read', 'mark_as_unread', 'delete_selected']

    fieldsets = (
        ('Notification Info', {
            'fields': ('user', 'title', 'message', 'notification_type', 'action_url')
        }),
        ('Status', {
            'fields': ('is_read', 'created_at', 'expires_at')
        }),
    )

    def mark_as_read(self, request, queryset):
        updated = queryset.update(is_read=True)
        self.message_user(request, f'{updated} notifications marked as read.')
    mark_as_read.short_description = "Mark selected notifications as read"

    def mark_as_unread(self, request, queryset):
        updated = queryset.update(is_read=False)
        self.message_user(request, f'{updated} notifications marked as unread.')
    mark_as_unread.short_description = "Mark selected notifications as unread"

    def notification_type_color(self, obj):
        colors = {
            'info': '#17a2b8',
            'warning': '#ffc107',
            'critical': '#dc3545',
            'success': '#28a745'
        }
        color = colors.get(obj.notification_type, '#000')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.notification_type
        )
    notification_type_color.short_description = 'Type'

@admin.register(AlertRule)
class AlertRuleAdmin(admin.ModelAdmin):
    list_display = ['name', 'trigger_type', 'threshold_value', 'is_active', 'notify_roles']
    list_filter = ['trigger_type', 'is_active', 'created_at']
    search_fields = ['name', 'description']
    list_editable = ['is_active', 'threshold_value']

    fieldsets = (
        ('Rule Details', {
            'fields': ('name', 'description')
        }),
        ('Trigger Configuration', {
            'fields': ('trigger_type', 'threshold_value')
        }),
        ('Notification Settings', {
            'fields': ('notify_roles', 'email_alert', 'is_active')
        }),
    )

@admin.register(NotificationSettings)
class NotificationSettingsAdmin(admin.ModelAdmin):
    list_display = ['user', 'email_notifications', 'browser_notifications', 'appointment_reminders', 'disease_alerts']
    list_filter = ['email_notifications', 'browser_notifications', 'appointment_reminders', 'disease_alerts']
    search_fields = ['user__username', 'user__email']

    fieldsets = (
        ('User', {
            'fields': ('user',)
        }),
        ('Notification Preferences', {
            'fields': ('email_notifications', 'browser_notifications')
        }),
        ('Alert Types', {
            'fields': ('appointment_reminders', 'disease_alerts', 'system_updates')
        }),
        ('Quiet Hours', {
            'fields': ('quiet_hours_start', 'quiet_hours_end')
        }),
    )
