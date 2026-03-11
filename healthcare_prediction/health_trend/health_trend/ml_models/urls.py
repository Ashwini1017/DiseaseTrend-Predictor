from django.urls import path
from . import views

app_name = 'ml_models'

urlpatterns = [
    path('risk-analysis/', views.risk_analysis_dashboard, name='risk_analysis'),
    path('calculate-risks/', views.calculate_risk_scores, name='calculate_risks'),
    path('anomaly-detection/', views.anomaly_detection_view, name='anomaly_detection'),
    path('detect-anomalies/', views.detect_anomalies_now, name='detect_anomalies'),
    path('symptom-prediction/', views.symptom_prediction_view, name='symptom_prediction'),
    path('seasonal-forecast/', views.seasonal_forecast_view, name='seasonal_forecast'),
    path('audit-logs/', views.audit_log_view, name='audit_logs'),
    path('model-performance/', views.model_performance_view, name='model_performance'),
    path('consent/', views.patient_consent_view, name='consent'),
]
