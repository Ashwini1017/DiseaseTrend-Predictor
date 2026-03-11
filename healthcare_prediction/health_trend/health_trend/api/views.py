from rest_framework import viewsets, status, views
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from patients.models import Patient, DiseaseRecord
from ml_models.models import RiskScore, AuditLog, AnomalyDetection, Consent
from alerts.models import Notification, AlertRule, ResourceAllocation
from api.serializers import (
    PatientListSerializer, PatientDetailSerializer, DiseaseRecordSerializer,
    RiskScoreSerializer, AuditLogSerializer, AnomalyDetectionSerializer,
    NotificationSerializer, AlertRuleSerializer, ResourceAllocationSerializer,
    ConsentSerializer, DashboardSummarySerializer
)
from django.db.models import Q, Count, F
from django.utils import timezone
from datetime import timedelta

# ========== PATIENT VIEWSET ==========
class PatientViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        # Filter based on user role
        user = self.request.user
        if user.profile.role in ['admin', 'doctor']:
            return Patient.objects.all()
        elif user.profile.role == 'analyst':
            return Patient.objects.all()
        else:  # patient
            return Patient.objects.filter(id=user.id)
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return PatientDetailSerializer
        return PatientListSerializer
    
    @action(detail=False, methods=['get'])
    def high_risk(self, request):
        """Get all high-risk patients"""
        high_risk = RiskScore.objects.filter(risk_level__in=['HIGH', 'CRITICAL']).select_related('patient')
        serializer = RiskScoreSerializer(high_risk, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def timeline(self, request, pk=None):
        """Get patient medical timeline"""
        patient = self.get_object()
        diseases = DiseaseRecord.objects.filter(patient=patient).order_by('-diagnosis_date')
        serializer = DiseaseRecordSerializer(diseases, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def audit_history(self, request, pk=None):
        """Get audit log for patient"""
        patient = self.get_object()
        audits = AuditLog.objects.filter(patient=patient).order_by('-timestamp')[:100]
        serializer = AuditLogSerializer(audits, many=True)
        return Response(serializer.data)


# ========== RISK SCORE VIEWSET ==========
class RiskScoreViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = RiskScore.objects.all().select_related('patient')
    serializer_class = RiskScoreSerializer
    permission_classes = [IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def by_location(self, request):
        """Get risk scores grouped by location"""
        location = request.query_params.get('location')
        if location:
            scores = RiskScore.objects.filter(
                patient__location=location
            ).select_related('patient').order_by('-risk_score')
            serializer = self.get_serializer(scores, many=True)
            return Response(serializer.data)
        return Response({'error': 'Location parameter required'}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def distribution(self, request):
        """Get distribution of risk levels"""
        dist = RiskScore.objects.values('risk_level').annotate(count=Count('id'))
        return Response(dist)


# ========== NOTIFICATION VIEWSET ==========
class NotificationViewSet(viewsets.ModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user).order_by('-created_at')
    
    @action(detail=False, methods=['get'])
    def unread(self, request):
        """Get all unread notifications"""
        unread = self.get_queryset().filter(status='UNREAD')
        serializer = self.get_serializer(unread, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'])
    def mark_all_read(self, request):
        """Mark all notifications as read"""
        self.get_queryset().update(status='READ', read_at=timezone.now())
        return Response({'success': True})
    
    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        """Mark single notification as read"""
        notification = self.get_object()
        notification.status = 'READ'
        notification.read_at = timezone.now()
        notification.save()
        return Response(self.get_serializer(notification).data)


# ========== RESOURCE ALLOCATION VIEWSET ==========
class ResourceAllocationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ResourceAllocation.objects.all()
    serializer_class = ResourceAllocationSerializer
    permission_classes = [IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def critical_shortage(self, request):
        """Get resources with critical shortage"""
        critical = ResourceAllocation.objects.filter(
            predicted_required__gt=F('current_available')
        )
        serializer = self.get_serializer(critical, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def by_location(self, request):
        """Get resource allocation by location"""
        location = request.query_params.get('location')
        if location:
            resources = self.queryset.filter(location=location)
            serializer = self.get_serializer(resources, many=True)
            return Response(serializer.data)
        return Response({'error': 'Location required'}, status=status.HTTP_400_BAD_REQUEST)


# ========== ANOMALY VISUALIZATION ==========
class AnomalyDetectionViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AnomalyDetectionSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        status_filter = self.request.query_params.get('status')
        if status_filter:
            return AnomalyDetection.objects.filter(status=status_filter).order_by('-detection_date')
        return AnomalyDetection.objects.all().order_by('-detection_date')
    
    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get all active anomalies"""
        active = AnomalyDetection.objects.filter(
            status__in=['DETECTED', 'INVESTIGATING']
        ).order_by('-anomaly_score')
        serializer = self.get_serializer(active, many=True)
        return Response(serializer.data)


# ========== DASHBOARD SUMMARY VIEW ==========
class DashboardSummaryView(views.APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get dashboard summary statistics"""
        # Calculate statistics
        total_patients = Patient.objects.count()
        total_disease_records = DiseaseRecord.objects.count()
        high_risk_patients = RiskScore.objects.filter(risk_level__in=['HIGH', 'CRITICAL']).count()
        active_anomalies = AnomalyDetection.objects.filter(status__in=['DETECTED', 'INVESTIGATING']).count()
        unread_notifications = Notification.objects.filter(user=request.user, status='UNREAD').count()
        pending_alerts = Notification.objects.filter(user=request.user, status='UNREAD').count()
        
        data = {
            'total_patients': total_patients,
            'total_disease_records': total_disease_records,
            'high_risk_patients': high_risk_patients,
            'active_anomalies': active_anomalies,
            'unread_notifications': unread_notifications,
            'pending_alerts': pending_alerts,
        }
        
        serializer = DashboardSummarySerializer(data)
        return Response(serializer.data)


# ========== AUDIT LOG VIEWSET ==========
class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.all().select_related('patient').order_by('-timestamp')
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        # Filter based on user permissions
        user = self.request.user
        if user.profile.role in ['admin']:
            return self.queryset
        else:
            # Analysts and doctors can only see logs for their operations
            return AuditLog.objects.filter(changed_by=user.username)
    
    @action(detail=False, methods=['get'])
    def since(self, request):
        """Get audit logs since a specific time"""
        days = request.query_params.get('days', 7)
        since_date = timezone.now() - timedelta(days=int(days))
        logs = self.get_queryset().filter(timestamp__gte=since_date)
        serializer = self.get_serializer(logs, many=True)
        return Response(serializer.data)
