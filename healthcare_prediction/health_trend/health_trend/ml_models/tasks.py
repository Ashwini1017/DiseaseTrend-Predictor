"""
Celery tasks for background job processing
Tasks will run asynchronously using Celery + Redis
"""

from celery import shared_task
from django.core.mail import send_mail
from django.utils import timezone
from datetime import timedelta
from patients.models import Patient, DiseaseRecord
from ml_models.models import RiskScore, AuditLog, Consent
from alerts.models import Notification, AlertRule, ResourceAllocation
from ml_models.ml_utils import risk_engine, anomaly_engine, seasonal_engine
from django.core.cache import cache
import logging

logger = logging.getLogger(__name__)

@shared_task
def update_all_risk_scores():
    """Update risk scores for all patients - runs hourly"""
    try:
        patients = Patient.objects.all()
        updated = 0
        
        for patient in patients:
            score, level, factors = risk_engine.calculate_risk_score(patient)
            RiskScore.objects.update_or_create(
                patient=patient,
                defaults={
                    'risk_score': score,
                    'risk_level': level,
                    'risk_factors': factors,
                    'updated_by': 'system_task'
                }
            )
            updated += 1
        
        logger.info(f"Risk scores updated for {updated} patients")
        return {'success': True, 'updated': updated}
    except Exception as e:
        logger.error(f"Error updating risk scores: {str(e)}")
        return {'success': False, 'error': str(e)}


@shared_task
def detect_anomalies():
    """Detect anomalies in disease patterns - runs hourly"""
    try:
        diseases = DiseaseRecord.objects.values_list('disease_name', flat=True).distinct()
        anomalies_found = 0
        
        for disease in diseases:
            zscore_anomalies = anomaly_engine.zscore_anomaly_detection(disease)
            
            for anomaly in zscore_anomalies:
                from ml_models.models import AnomalyDetection
                AnomalyDetection.objects.get_or_create(
                    disease_name=disease,
                    location='Global',
                    defaults={
                        'anomaly_score': anomaly['anomaly_score'],
                        'status': 'DETECTED',
                        'severity': anomaly['severity'].upper(),
                        'description': f"Z-score: {anomaly['z_score']:.2f}"
                    }
                )
                anomalies_found += 1
        
        logger.info(f"Detected {anomalies_found} anomalies")
        return {'success': True, 'anomalies': anomalies_found}
    except Exception as e:
        logger.error(f"Error detecting anomalies: {str(e)}")
        return {'success': False, 'error': str(e)}


@shared_task
def send_pending_alerts():
    """Send pending alert notifications via email - runs every 5 minutes"""
    try:
        # Get critical unread notifications that haven't been emailed
        critical_notifs = Notification.objects.filter(
            priority='CRITICAL',
            status='UNREAD',
            email_sent=False
        )
        
        sent_count = 0
        for notif in critical_notifs:
            try:
                subject = f"CRITICAL ALERT: {notif.title}"
                message = f"""
Priority: CRITICAL
Alert Type: {notif.alert_type}

{notif.message}

Please log in immediately to the Disease Trend Analytics system.
"""
                send_mail(
                    subject,
                    message,
                    'system@diseasetrendanalytics.com',
                    [notif.user.email],
                    fail_silently=False
                )
                
                notif.email_sent = True
                notif.email_sent_at = timezone.now()
                notif.save()
                sent_count += 1
            except Exception as e:
                logger.error(f"Error sending email to {notif.user.email}: {str(e)}")
        
        logger.info(f"Sent {sent_count} alert emails")
        return {'success': True, 'sent': sent_count}
    except Exception as e:
        logger.error(f"Error sending alerts: {str(e)}")
        return {'success': False, 'error': str(e)}


@shared_task
def cleanup_old_notifications():
    """Remove old notifications and audit logs - runs daily"""
    try:
        # Delete notifications older than 90 days
        cutoff_date = timezone.now() - timedelta(days=90)
        deleted_notifs = Notification.objects.filter(created_at__lt=cutoff_date).delete()
        
        # Delete audit logs older than 1 year
        cutoff_date = timezone.now() - timedelta(days=365)
        deleted_audits = AuditLog.objects.filter(timestamp__lt=cutoff_date).delete()
        
        logger.info(f"Cleaned up {deleted_notifs[0]} notifications and {deleted_audits[0]} audit logs")
        return {'success': True}
    except Exception as e:
        logger.error(f"Error cleaning up: {str(e)}")
        return {'success': False, 'error': str(e)}


@shared_task
def forecast_seasonal_diseases():
    """Generate seasonal disease forecasts - runs weekly"""
    try:
        diseases = DiseaseRecord.objects.values_list('disease_name', flat=True).distinct()
        forecasted = 0
        
        for disease in diseases:
            predictions = seasonal_engine.predict_seasonal_surge(disease, months_ahead=6)
            
            # Cache the forecast
            cache.set(f'seasonal_forecast_{disease}', predictions, 604800)  # 7 days
            forecasted += 1
        
        logger.info(f"Generated seasonal forecasts for {forecasted} diseases")
        return {'success': True, 'forecasted': forecasted}
    except Exception as e:
        logger.error(f"Error generating forecasts: {str(e)}")
        return {'success': False, 'error': str(e)}


@shared_task
def predict_resource_needs():
    """Predict resource allocation needs - runs daily"""
    try:
        from alerts.models import ResourceAllocation
        
        locations = Patient.objects.values_list('location', flat=True).distinct()
        
        for location in locations:
            patients = Patient.objects.filter(location=location)
            high_risk = RiskScore.objects.filter(
                patient__location=location,
                risk_level__in=['HIGH', 'CRITICAL']
            ).count()
            
            # Predict bed needs (simple model: 1 bed per 5 high-risk patients)
            predicted_beds = max(high_risk // 5, 1)
            
            ResourceAllocation.objects.update_or_create(
                location=location,
                resource_type='BEDS',
                defaults={
                    'predicted_required': predicted_beds,
                    'forecast_date': timezone.now() + timedelta(days=7),
                    'confidence_level': 0.8
                }
            )
        
        logger.info(f"Updated resource predictions for {len(list(locations))} locations")
        return {'success': True}
    except Exception as e:
        logger.error(f"Error predicting resources: {str(e)}")
        return {'success': False, 'error': str(e)}


@shared_task
def check_alert_rules():
    """Check if alert rules are triggered - runs every 30 minutes"""
    try:
        rules = AlertRule.objects.filter(is_active=True)
        alerts_created = 0
        
        for rule in rules:
            triggered = check_single_rule(rule)
            if triggered:
                alerts_created += 1
        
        logger.info(f"Created {alerts_created} alerts from triggered rules")
        return {'success': True, 'created': alerts_created}
    except Exception as e:
        logger.error(f"Error checking rules: {str(e)}")
        return {'success': False, 'error': str(e)}


def check_single_rule(rule):
    """Check if a specific alert rule is triggered"""
    try:
        if rule.trigger_type == 'RISK_THRESHOLD':
            high_risk = RiskScore.objects.filter(risk_score__gte=rule.threshold_value)
            if high_risk.count() > 0:
                create_rule_alert(rule, f"{high_risk.count()} patients above risk threshold")
                return True
        
        elif rule.trigger_type == 'CASE_COUNT':
            recent_cases = DiseaseRecord.objects.filter(
                diagnosis_date__gte=timezone.now() - timedelta(days=1)
            ).count()
            if recent_cases >= rule.threshold_value:
                create_rule_alert(rule, f"{recent_cases} new cases detected")
                return True
        
        return False
    except Exception as e:
        logger.error(f"Error checking rule {rule.id}: {str(e)}")
        return False


def create_rule_alert(rule, message):
    """Create notification from alert rule"""
    notify_roles = [r.strip() for r in rule.notify_roles.split(',')]
    
    from django.contrib.auth.models import User
    users = User.objects.filter(profile__role__in=notify_roles)
    
    for user in users:
        Notification.objects.create(
            user=user,
            alert_type=f'RULE_{rule.trigger_type}',
            title=f"Alert: {rule.name}",
            message=message,
            priority='HIGH'
        )
