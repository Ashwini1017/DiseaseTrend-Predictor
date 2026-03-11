from rest_framework import serializers
from patients.models import Patient, DiseaseRecord
from accounts.models import Profile
from ml_models.models import RiskScore, AuditLog, AnomalyDetection, Consent
from alerts.models import Notification, AlertRule, ResourceAllocation

# ========== PATIENT SERIALIZERS ==========
class PatientListSerializer(serializers.ModelSerializer):
    risk_score = serializers.SerializerMethodField()
    disease_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Patient
        fields = ['id', 'name', 'age', 'gender', 'location', 'blood_type', 'risk_score', 'disease_count', 'created_at']
    
    def get_risk_score(self, obj):
        try:
            return obj.risk_score.risk_score
        except:
            return None
    
    def get_disease_count(self, obj):
        return obj.diseaserecord_set.count()


class PatientDetailSerializer(serializers.ModelSerializer):
    diseases = serializers.SerializerMethodField()
    risk_info = serializers.SerializerMethodField()
    
    class Meta:
        model = Patient
        fields = '__all__'
    
    def get_diseases(self, obj):
        return DiseaseRecord.objects.filter(patient=obj).values('disease_name', 'diagnosis_date', 'severity')
    
    def get_risk_info(self, obj):
        try:
            rs = obj.risk_score
            return {
                'score': rs.risk_score,
                'level': rs.risk_level,
                'factors': rs.risk_factors
            }
        except:
            return None


class DiseaseRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = DiseaseRecord
        fields = '__all__'


# ========== RISK SCORE SERIALIZERS ==========
class RiskScoreSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.name', read_only=True)
    
    class Meta:
        model = RiskScore
        fields = ['id', 'patient', 'patient_name', 'risk_score', 'risk_level', 'risk_factors', 'last_updated']


# ========== AUDIT LOG SERIALIZERS ==========
class AuditLogSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.name', read_only=True)
    
    class Meta:
        model = AuditLog
        fields = '__all__'


# ========== ANOMALY DETECTION SERIALIZERS ==========
class AnomalyDetectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AnomalyDetection
        fields = '__all__'


# ========== NOTIFICATION SERIALIZERS ==========
class NotificationSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = Notification
        fields = ['id', 'user', 'user_name', 'notification_type', 'title', 'message', 'is_read', 'created_at', 'action_url', 'expires_at']


# ========== ALERT RULE SERIALIZERS ==========
class AlertRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = AlertRule
        fields = '__all__'


# ========== RESOURCE ALLOCATION SERIALIZERS ==========
class ResourceAllocationSerializer(serializers.ModelSerializer):
    allocation_percentage = serializers.SerializerMethodField()
    
    class Meta:
        model = ResourceAllocation
        fields = ['id', 'location', 'resource_type', 'current_available', 'predicted_required', 'allocation_percentage']
    
    def get_allocation_percentage(self, obj):
        if obj.current_available > 0:
            return (obj.predicted_required / obj.current_available) * 100
        return 0


# ========== CONSENT SERIALIZERS ==========
class ConsentSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.name', read_only=True)
    
    class Meta:
        model = Consent
        fields = '__all__'


# ========== DASHBOARD SERIALIZERS ==========
class DashboardSummarySerializer(serializers.Serializer):
    total_patients = serializers.IntegerField()
    total_disease_records = serializers.IntegerField()
    high_risk_patients = serializers.IntegerField()
    active_anomalies = serializers.IntegerField()
    unread_notifications = serializers.IntegerField()
    pending_alerts = serializers.IntegerField()
