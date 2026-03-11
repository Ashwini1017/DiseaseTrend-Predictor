from django.urls import path, include
from rest_framework.routers import DefaultRouter
from api.views import (
    PatientViewSet, RiskScoreViewSet, NotificationViewSet,
    ResourceAllocationViewSet, AnomalyDetectionViewSet,
    DashboardSummaryView, AuditLogViewSet
)

router = DefaultRouter()
router.register(r'patients', PatientViewSet, basename='patient')
router.register(r'risk-scores', RiskScoreViewSet, basename='risk-score')
router.register(r'notifications', NotificationViewSet, basename='notification')
router.register(r'resources', ResourceAllocationViewSet, basename='resource')
router.register(r'anomalies', AnomalyDetectionViewSet, basename='anomaly')
router.register(r'audit-logs', AuditLogViewSet, basename='audit-log')

urlpatterns = [
    path('', include(router.urls)),
    path('dashboard-summary/', DashboardSummaryView.as_view(), name='dashboard-summary'),
]
