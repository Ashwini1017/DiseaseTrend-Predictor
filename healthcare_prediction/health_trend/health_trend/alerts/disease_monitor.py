"""
Disease monitoring and alert utilities
"""
from django.utils import timezone
from datetime import timedelta
from django.db.models import Count
from patients.models import DiseaseRecord
from alerts.models import AlertRule, Notification
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

def get_disease_trends(disease_name=None, days=7):
    """
    Get disease case trends for the specified time period
    Returns: dict with disease trends and growth rates
    """
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=days)

    # Get disease records in the time window
    queryset = DiseaseRecord.objects.filter(
        diagnosis_date__range=[start_date, end_date]
    )

    if disease_name:
        queryset = queryset.filter(disease_name=disease_name)

    # Group by disease and date
    disease_trends = {}
    records = queryset.values('disease_name', 'diagnosis_date').annotate(
        case_count=Count('id')
    ).order_by('disease_name', 'diagnosis_date')

    for record in records:
        disease = record['disease_name']
        date = record['diagnosis_date']
        count = record['case_count']

        if disease not in disease_trends:
            disease_trends[disease] = {}

        disease_trends[disease][date] = count

    return disease_trends

def calculate_growth_rate(disease_name, days=7):
    """
    Calculate the growth rate for a specific disease
    Returns: dict with current_cases, previous_cases, growth_rate, percentage_increase
    """
    end_date = timezone.now().date()
    mid_date = end_date - timedelta(days=days//2)
    start_date = end_date - timedelta(days=days)

    # Current period (last half)
    current_cases = DiseaseRecord.objects.filter(
        disease_name=disease_name,
        diagnosis_date__range=[mid_date, end_date]
    ).count()

    # Previous period (first half)
    previous_cases = DiseaseRecord.objects.filter(
        disease_name=disease_name,
        diagnosis_date__range=[start_date, mid_date]
    ).count()

    growth_rate = 0
    percentage_increase = 0

    if previous_cases > 0:
        growth_rate = (current_cases - previous_cases) / previous_cases
        percentage_increase = growth_rate * 100

    return {
        'disease_name': disease_name,
        'current_cases': current_cases,
        'previous_cases': previous_cases,
        'growth_rate': growth_rate,
        'percentage_increase': percentage_increase,
        'time_window_days': days
    }

def check_disease_increase_alerts():
    """
    Check all active disease increase alert rules and create notifications
    """
    active_rules = AlertRule.objects.filter(
        is_active=True,
        trigger_type__in=['DISEASE_INCREASE', 'DISEASE_SPIKE']
    )

    alerts_created = 0

    for rule in active_rules:
        try:
            if rule.trigger_type == 'DISEASE_INCREASE':
                alerts_created += check_disease_growth_alert(rule)
            elif rule.trigger_type == 'DISEASE_SPIKE':
                alerts_created += check_disease_spike_alert(rule)
        except Exception as e:
            logger.error(f"Error processing alert rule {rule.name}: {str(e)}")

    return alerts_created

def check_disease_growth_alert(rule):
    """
    Check if disease growth exceeds threshold and create alerts
    """
    alerts_created = 0

    if rule.disease_name:
        # Check specific disease
        diseases_to_check = [rule.disease_name]
    else:
        # Check all diseases
        diseases_to_check = DiseaseRecord.objects.values_list(
            'disease_name', flat=True
        ).distinct()

    for disease_name in diseases_to_check:
        growth_data = calculate_growth_rate(
            disease_name,
            days=rule.time_window_days
        )

        if growth_data['percentage_increase'] >= rule.threshold_value:
            alerts_created += create_disease_increase_alert(
                growth_data, rule, 'growth'
            )

    return alerts_created

def check_disease_spike_alert(rule):
    """
    Check for sudden disease spikes (daily case increases)
    """
    alerts_created = 0
    days = rule.time_window_days

    if rule.disease_name:
        diseases_to_check = [rule.disease_name]
    else:
        diseases_to_check = DiseaseRecord.objects.values_list(
            'disease_name', flat=True
        ).distinct()

    for disease_name in diseases_to_check:
        trends = get_disease_trends(disease_name, days)

        if disease_name in trends:
            daily_cases = list(trends[disease_name].values())

            # Check for consecutive days with high case counts
            if len(daily_cases) >= 3:
                recent_avg = sum(daily_cases[-3:]) / 3
                previous_avg = sum(daily_cases[:-3]) / max(1, len(daily_cases) - 3)

                if previous_avg > 0:
                    spike_rate = (recent_avg - previous_avg) / previous_avg * 100

                    if spike_rate >= rule.threshold_value:
                        spike_data = {
                            'disease_name': disease_name,
                            'recent_avg': recent_avg,
                            'previous_avg': previous_avg,
                            'spike_rate': spike_rate,
                            'time_window_days': days
                        }
                        alerts_created += create_disease_increase_alert(
                            spike_data, rule, 'spike'
                        )

    return alerts_created

def create_disease_increase_alert(data, rule, alert_type):
    """
    Create disease increase alert notifications
    """
    alerts_created = 0

    # Get users to notify based on roles
    roles = [role.strip() for role in rule.notify_roles.split(',')]
    users_to_notify = User.objects.filter(profile__role__in=roles)

    alert_title = ""
    alert_message = ""
    notification_type = "warning"

    if alert_type == 'growth':
        alert_title = f"🚨 Disease Growth Alert: {data['disease_name']}"
        alert_message = f"""⚠ CRITICAL ALERT: {data['disease_name']} cases are increasing rapidly!

📈 Growth Rate: {data['percentage_increase']:.1f}%
📊 Current Period: {data['current_cases']} cases
📊 Previous Period: {data['previous_cases']} cases
⏰ Time Window: {data['time_window_days']} days

Immediate action recommended. Please review patient records and consider preventive measures."""

        if data['percentage_increase'] > 50:
            notification_type = "critical"

    elif alert_type == 'spike':
        alert_title = f"⚡ Disease Spike Alert: {data['disease_name']}"
        alert_message = f"""🚨 URGENT ALERT: Sudden spike detected in {data['disease_name']} cases!

📈 Spike Rate: {data['spike_rate']:.1f}%
📊 Recent Average: {data['recent_avg']:.1f} cases/day
📊 Previous Average: {data['previous_avg']:.1f} cases/day
⏰ Monitoring Window: {data['time_window_days']} days

This indicates a potential outbreak. Immediate investigation required."""

        notification_type = "critical"

    # Create notifications for each user
    for user in users_to_notify:
        try:
            # Check if similar alert was created recently (avoid spam)
            recent_alert = Notification.objects.filter(
                user=user,
                title__icontains=data['disease_name'],
                created_at__gte=timezone.now() - timedelta(hours=6)
            ).exists()

            if not recent_alert:
                notification = Notification.objects.create(
                    user=user,
                    title=alert_title,
                    message=alert_message,
                    notification_type=notification_type,
                    action_url='/patients/disease-records/',
                )
                alerts_created += 1

                # Send email if enabled
                if rule.email_alert:
                    try:
                        from alerts.models import NotificationSettings
                        settings_obj = NotificationSettings.objects.get(user=user)
                        if settings_obj.email_notifications and settings_obj.disease_alerts:
                            send_disease_alert_email(user, alert_title, alert_message)
                    except NotificationSettings.DoesNotExist:
                        # Send email by default if no settings
                        send_disease_alert_email(user, alert_title, alert_message)

        except Exception as e:
            logger.error(f"Error creating notification for user {user.username}: {str(e)}")

    return alerts_created

def send_disease_alert_email(user, subject, message):
    """
    Send disease alert email to user
    """
    try:
        full_message = f"""{message}

---
This is an automated alert from the Healthcare Prediction System.
Please log in to review detailed information: {settings.SITE_URL}/alerts/notifications/

To manage your alert preferences: {settings.SITE_URL}/alerts/settings/
"""

        send_mail(
            subject=subject,
            message=full_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True,
        )
    except Exception as e:
        logger.error(f"Error sending email to {user.email}: {str(e)}")

def get_disease_alert_summary():
    """
    Get summary of current disease alerts and trends
    """
    summary = {
        'total_alerts_today': 0,
        'active_diseases': [],
        'trending_diseases': [],
        'critical_alerts': 0
    }

    today = timezone.now().date()
    week_ago = today - timedelta(days=7)

    # Count today's alerts
    summary['total_alerts_today'] = Notification.objects.filter(
        created_at__date=today,
        title__icontains='Disease'
    ).count()

    # Get active diseases (with cases in last 7 days)
    active_diseases = DiseaseRecord.objects.filter(
        diagnosis_date__gte=week_ago
    ).values('disease_name').annotate(
        case_count=Count('id')
    ).order_by('-case_count')[:10]

    summary['active_diseases'] = list(active_diseases)

    # Get trending diseases (growth rate > 20%)
    for disease in active_diseases:
        growth = calculate_growth_rate(disease['disease_name'], days=7)
        if growth['percentage_increase'] > 20:
            summary['trending_diseases'].append({
                'name': disease['disease_name'],
                'cases': disease['case_count'],
                'growth_rate': growth['percentage_increase']
            })

    # Count critical alerts
    summary['critical_alerts'] = Notification.objects.filter(
        notification_type='critical',
        created_at__date=today
    ).count()

    return summary