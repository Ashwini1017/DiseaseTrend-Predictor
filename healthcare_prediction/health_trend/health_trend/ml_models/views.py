from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.http import JsonResponse
from django.db.models import Count, Q, Avg
from django.utils import timezone
from datetime import timedelta
from ml_models.models import RiskScore, AuditLog, AnomalyDetection, Consent, ModelVersion
from ml_models.ml_utils import risk_engine, anomaly_engine, symptom_engine, seasonal_engine
from patients.models import Patient, DiseaseRecord
from accounts.decorators import role_required
import json

@login_required
@role_required(['admin', 'doctor', 'analyst'])
def risk_analysis_dashboard(request):
    """Display patient risk analysis dashboard"""
    # Get all risk scores
    risk_scores = RiskScore.objects.select_related('patient').order_by('-risk_score')
    
    # Risk distribution
    risk_dist = RiskScore.objects.values('risk_level').annotate(count=Count('id'))
    risk_dict = {item['risk_level']: item['count'] for item in risk_dist}
    
    context = {
        'risk_scores': risk_scores[:50],
        'risk_distribution': risk_dict,
        'total_patients': Patient.objects.count(),
        'high_risk_count': RiskScore.objects.filter(risk_level__in=['HIGH', 'CRITICAL']).count(),
    }
    return render(request, 'ml_models/risk_analysis.html', context)


@login_required
@role_required(['admin', 'doctor'])
def calculate_risk_scores(request):
    """Recalculate risk scores for all OR specific patients"""
    if request.method == 'POST':
        patient_ids = request.POST.getlist('patient_ids')
        
        if patient_ids:
            patients = Patient.objects.filter(id__in=patient_ids)
        else:
            patients = Patient.objects.all()
        
        updated_count = 0
        for patient in patients:
            score, level, factors = risk_engine.calculate_risk_score(patient)
            risk_obj, created = RiskScore.objects.update_or_create(
                patient=patient,
                defaults={
                    'risk_score': score,
                    'risk_level': level,
                    'risk_factors': factors,
                    'updated_by': request.user.username
                }
            )
            updated_count += 1
        
        return JsonResponse({
            'success': True,
            'message': f'Updated {updated_count} risk scores',
            'updated_count': updated_count
        })
    
    patients = Patient.objects.all()
    return render(request, 'ml_models/calculate_risks.html', {'patients': patients})


@login_required
@role_required(['admin', 'analyst'])
def anomaly_detection_view(request):
    """Display detected anomalies"""
    anomalies = AnomalyDetection.objects.filter(
        status__in=['DETECTED', 'INVESTIGATING']
    ).order_by('-anomaly_score')
    
    # Group by disease
    disease_anomalies = {}
    for anomaly in anomalies:
        disease = anomaly.disease_name
        if disease not in disease_anomalies:
            disease_anomalies[disease] = []
        disease_anomalies[disease].append(anomaly)
    
    context = {
        'anomalies': anomalies[:100],
        'disease_anomalies': disease_anomalies,
        'total_active': anomalies.filter(status__in=['DETECTED', 'INVESTIGATING']).count(),
    }
    return render(request, 'ml_models/anomaly_detection.html', context)


@login_required
@require_http_methods(["POST"])
def detect_anomalies_now(request):
    """Trigger anomaly detection for a disease"""
    disease_name = request.POST.get('disease_name')
    
    if not disease_name:
        return JsonResponse({'success': False, 'error': 'Disease name required'})
    
    # Z-score detection
    zscore_anomalies = anomaly_engine.zscore_anomaly_detection(disease_name)
    
    # Store results
    for anomaly in zscore_anomalies:
        AnomalyDetection.objects.create(
            disease_name=disease_name,
            location='Global',  # Can be enhanced with geo-location
            anomaly_score=anomaly['anomaly_score'],
            status='DETECTED',
            severity=anomaly['severity'].upper(),
            description=f"Z-score anomaly: {anomaly['z_score']:.2f} on {anomaly['index']}"
        )
    
    return JsonResponse({
        'success': True,
        'anomalies_detected': len(zscore_anomalies),
        'message': f'Detected {len(zscore_anomalies)} anomalies for {disease_name}'
    })


@login_required
@role_required(['admin', 'analyst'])
def symptom_prediction_view(request):
    """Symptom to disease prediction interface"""
    if request.method == 'POST':
        symptoms = request.POST.getlist('symptoms')
        predictions = symptom_engine.top_predictions(symptoms, top_k=5)
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'predictions': predictions})
        
        context = {'predictions': predictions, 'symptoms': symptoms}
        return render(request, 'ml_models/symptom_prediction.html', context)
    
    return render(request, 'ml_models/symptom_prediction.html')


@login_required
@role_required(['admin', 'analyst'])
def seasonal_forecast_view(request):
    """Seasonal disease forecasting"""
    diseases = DiseaseRecord.objects.values_list('disease_name', flat=True).distinct()
    
    forecasts = {}
    for disease in diseases:
        forecasts[disease] = seasonal_engine.predict_seasonal_surge(disease, months_ahead=3)
    
    context = {
        'forecasts': forecasts,
        'diseases': list(diseases),
    }
    return render(request, 'ml_models/seasonal_forecast.html', context)


@login_required
@role_required(['admin'])
def audit_log_view(request):
    """View audit logs of patient data changes"""
    # Get audit logs
    logs = AuditLog.objects.select_related('patient').order_by('-timestamp')
    
    # Filters
    action = request.GET.get('action')
    patient_id = request.GET.get('patient_id')
    days = int(request.GET.get('days', 30))
    
    cutoff_date = timezone.now() - timedelta(days=days)
    logs = logs.filter(timestamp__gte=cutoff_date)
    
    if action:
        logs = logs.filter(action=action)
    
    if patient_id:
        logs = logs.filter(patient_id=patient_id)
    
    context = {
        'logs': logs[:500],
        'action_filter': action,
        'patient_filter': patient_id,
        'days_filter': days,
        'actions': ['CREATE', 'UPDATE', 'DELETE', 'VIEW'],
        'patients': Patient.objects.all()
    }
    return render(request, 'ml_models/audit_log.html', context)


@login_required
@role_required(['admin', 'analyst'])
def model_performance_view(request):
    """View trained model versions and their performance"""
    models = ModelVersion.objects.order_by('-training_date')
    
    context = {
        'models': models,
        'active_models': models.filter(is_active=True),
    }
    return render(request, 'ml_models/model_performance.html', context)


@login_required
def patient_consent_view(request):
    """Manage patient data sharing consent"""
    try:
        consent = request.user.patient.consent
    except:
        consent = None
    
    if request.method == 'POST':
        # Update consent
        data_sharing = request.POST.get('data_sharing') == 'on'
        research = request.POST.get('research') == 'on'
        notification = request.POST.get('notification') == 'on'
        
        if not consent:
            from ml_models.models import Consent
            consent = Consent.objects.create(patient=request.user.patient)
        
        consent.data_sharing_approved = data_sharing
        consent.research_approved = research
        consent.notification_approved = notification
        consent.consent_date = timezone.now()
        consent.save()
        
        return JsonResponse({'success': True, 'message': 'Consent updated'})
    
    context = {'consent': consent}
    return render(request, 'ml_models/patient_consent.html', context)
