from django.urls import path
from . import views

app_name = 'alerts'

urlpatterns = [
    # API endpoints
    path('api/notifications/', views.get_notifications, name='get_notifications'),
    path('api/notifications/<int:notification_id>/read/', views.mark_notification_read, name='mark_read'),
    path('api/notifications/mark-all-read/', views.mark_all_read, name='mark_all_read'),
    path('api/notifications/<int:notification_id>/delete/', views.delete_notification, name='delete_notification'),
    path('api/notifications/bulk-delete/', views.bulk_delete, name='bulk_delete'),
    path('api/notifications/bulk-mark-read/', views.bulk_mark_read, name='bulk_mark_read'),
    path('api/rules/', views.alert_rules_api, name='alert_rules_api'),
    path('api/rules/<int:rule_id>/', views.alert_rule_detail_api, name='alert_rule_detail_api'),
    path('api/check-diseases/', views.check_diseases_api, name='check_diseases_api'),
    path('notifications/', views.notification_center, name='notification_center'),
    path('settings/', views.notification_settings, name='notification_settings'),
    path('rules/', views.alert_rules_view, name='alert_rules'),
]
