from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.http import JsonResponse
from django.db.models import Count, Q
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from django.contrib import messages
from alerts.models import Notification, AlertRule, NotificationSettings
from accounts.decorators import role_required
import json

@login_required
def get_notifications(request):
    """API to get notifications for the user"""
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')[:50]
    data = []
    for n in notifications:
        data.append({
            'id': n.id,
            'title': n.title,
            'message': n.message,
            'notification_type': n.notification_type,
            'created_at': n.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'is_read': n.is_read,
            'action_url': n.action_url,
        })
    unread_count = Notification.objects.filter(user=request.user, is_read=False).count()
    return JsonResponse({'notifications': data, 'unread_count': unread_count})

@login_required
@require_http_methods(["POST"])
def mark_notification_read(request, notification_id):
    """Mark notification as read"""
    notification = get_object_or_404(Notification, id=notification_id, user=request.user)
    notification.is_read = True
    notification.save()
    return JsonResponse({'success': True})

@login_required
@require_http_methods(["POST"])
def mark_all_read(request):
    """Mark all notifications as read"""
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return JsonResponse({'success': True})

@login_required
@require_http_methods(["POST"])
def delete_notification(request, notification_id):
    """Delete notification"""
    notification = get_object_or_404(Notification, id=notification_id, user=request.user)
    notification.delete()
    return JsonResponse({'success': True})

@login_required
@require_http_methods(["POST"])
def bulk_delete(request):
    """Bulk delete notifications"""
    try:
        data = json.loads(request.body)
        notification_ids = data.get('notification_ids', [])
    except Exception:
        notification_ids = request.POST.getlist('notification_ids[]')
    if notification_ids:
        Notification.objects.filter(user=request.user, id__in=notification_ids).delete()
    return JsonResponse({'success': True})

@login_required
@require_http_methods(["POST"])
def bulk_mark_read(request):
    """Bulk mark notifications as read"""
    try:
        data = json.loads(request.body)
        notification_ids = data.get('notification_ids', [])
    except Exception:
        notification_ids = request.POST.getlist('notification_ids[]')
    if notification_ids:
        Notification.objects.filter(user=request.user, id__in=notification_ids).update(is_read=True)
    return JsonResponse({'success': True})

@login_required
def notification_center(request):
    """User notification center"""
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    status_filter = request.GET.get('status', 'all')
    type_filter = request.GET.get('type', 'all')

    if status_filter == 'unread':
        notifications = notifications.filter(is_read=False)
    elif status_filter == 'read':
        notifications = notifications.filter(is_read=True)

    if type_filter != 'all':
        notifications = notifications.filter(notification_type=type_filter)

    unread_count = Notification.objects.filter(user=request.user, is_read=False).count()
    context = {
        'notifications': notifications[:100],
        'unread_count': unread_count,
        'status_filter': status_filter,
        'type_filter': type_filter,
    }
    return render(request, 'alerts/notification_center.html', context)

@login_required
def notification_settings(request):
    """User notification settings"""
    settings_obj, created = NotificationSettings.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        settings_obj.email_notifications = request.POST.get('email_notifications') == 'on'
        settings_obj.browser_notifications = request.POST.get('browser_notifications') == 'on'
        settings_obj.appointment_reminders = request.POST.get('appointment_reminders') == 'on'
        settings_obj.disease_alerts = request.POST.get('disease_alerts') == 'on'
        settings_obj.system_updates = request.POST.get('system_updates') == 'on'
        settings_obj.save()
        messages.success(request, 'Notification settings updated successfully.')
        return redirect('alerts:notification_settings')

    context = {
        'settings': settings_obj,
    }
    return render(request, 'alerts/notification_settings.html', context)

# Alert generation logic
def create_disease_outbreak_alert(disease_name, increase_percentage, region='this region'):
    """Create alert for disease outbreak"""
    from django.contrib.auth.models import User
    admins = User.objects.filter(profile__role='admin')
    for admin in admins:
        Notification.objects.create(
            user=admin,
            title=f"Disease Outbreak Alert: {disease_name}",
            message=f"⚠ Alert: {disease_name} cases predicted to increase by {increase_percentage}% next week in {region}.",
            notification_type='critical',
            action_url='/ml/predict/',
        )
        # Send email if enabled
        try:
            settings_obj = NotificationSettings.objects.get(user=admin)
            if settings_obj.email_notifications and settings_obj.disease_alerts:
                send_mail(
                    subject=f"Disease Outbreak Alert: {disease_name}",
                    message=f"High probability of {disease_name} outbreak detected. Cases predicted to increase by {increase_percentage}%.\n\nView details: {settings.SITE_URL}/ml/predict/",
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[admin.email],
                    fail_silently=True,
                )
        except NotificationSettings.DoesNotExist:
            # Send email by default if no settings
            send_mail(
                subject=f"Disease Outbreak Alert: {disease_name}",
                message=f"High probability of {disease_name} outbreak detected. Cases predicted to increase by {increase_percentage}%.",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[admin.email],
                fail_silently=True,
            )

def check_threshold_and_alert(predicted_cases, disease_name):
    """Check if predicted cases exceed threshold and create alert"""
    if predicted_cases > 100:
        create_disease_outbreak_alert(disease_name, 35)  # Example percentage

@login_required
@require_http_methods(["POST"])
def check_diseases_api(request):
    """API endpoint to manually trigger disease monitoring checks"""
    from .disease_monitor import check_disease_increase_alerts
    alerts_created = check_disease_increase_alerts()
    return JsonResponse({'alerts_created': alerts_created})

@login_required
@role_required(['admin', 'analyst'])
@require_http_methods(["GET", "POST"])
def alert_rules_api(request):
    """API for alert rules CRUD operations"""
    if request.method == 'GET':
        rules = AlertRule.objects.all().values(
            'id', 'name', 'description', 'trigger_type', 'threshold_value', 
            'disease_name', 'time_window_days', 'notify_roles', 'email_alert', 'is_active'
        )
        return JsonResponse({'rules': list(rules)})
    elif request.method == 'POST':
        try:
            if request.content_type == 'application/json':
                data = json.loads(request.body)
            else:
                data = request.POST
            rule = AlertRule.objects.create(
                name=data.get('name'),
                description=data.get('description', ''),
                trigger_type=data.get('trigger_type'),
                threshold_value=float(data.get('threshold', 0)),
                disease_name=data.get('disease_name') or None,
                time_window_days=int(data.get('time_window', 7)),
                notify_roles=data.get('notify_roles', 'admin,doctor'),
                email_alert=data.get('email_alert') is True
            )
            return JsonResponse({'success': True, 'rule_id': rule.id}, status=201)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)

@login_required
@role_required(['admin', 'analyst'])
@require_http_methods(["GET", "PUT", "DELETE"])
def alert_rule_detail_api(request, rule_id):
    """API for individual alert rule operations"""
    try:
        rule = AlertRule.objects.get(id=rule_id)
    except AlertRule.DoesNotExist:
        return JsonResponse({'error': 'Rule not found'}, status=404)
    
    if request.method == 'GET':
        data = {
            'id': rule.id,
            'name': rule.name,
            'description': rule.description,
            'trigger_type': rule.trigger_type,
            'threshold_value': rule.threshold_value,
            'disease_name': rule.disease_name,
            'time_window_days': rule.time_window_days,
            'notify_roles': rule.notify_roles,
            'email_alert': rule.email_alert,
            'is_active': rule.is_active
        }
        return JsonResponse(data)
    elif request.method == 'PUT':
        try:
            if request.content_type == 'application/json':
                data = json.loads(request.body)
            else:
                data = request.POST
            rule.name = data.get('name', rule.name)
            rule.description = data.get('description', rule.description)
            rule.trigger_type = data.get('trigger_type', rule.trigger_type)
            rule.threshold_value = float(data.get('threshold', rule.threshold_value))
            rule.disease_name = data.get('disease_name') or None
            rule.time_window_days = int(data.get('time_window', rule.time_window_days))
            rule.notify_roles = data.get('notify_roles', rule.notify_roles)
            rule.email_alert = data.get('email_alert') is True
            rule.save()
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
    elif request.method == 'DELETE':
        rule.delete()
        return JsonResponse({'success': True})

@login_required
@role_required(['admin', 'analyst'])
def alert_rules_view(request):
    rules = AlertRule.objects.all()

    # Get disease monitoring summary
    from .disease_monitor import get_disease_alert_summary
    alert_summary = get_disease_alert_summary()

    context = {
        'alert_rules': rules,
        'trigger_types': AlertRule.TRIGGER_TYPES,
        'alert_summary': alert_summary,
    }
    return render(request, 'alerts/alert_rules.html', context)
