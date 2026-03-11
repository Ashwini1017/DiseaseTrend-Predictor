from django.core.management.base import BaseCommand
from patients.models import Patient
from ml_models.models import RiskScore, Consent
from alerts.models import Notification, AlertRule, ResourceAllocation
from django.contrib.auth import get_user_model
import random
from datetime import datetime, timedelta

User = get_user_model()

class Command(BaseCommand):
    help = 'Populate database with demo patients, risk scores, notifications, and alerts.'

    def handle(self, *args, **options):
        self.stdout.write('Seeding demo data...')

        # create superuser if not exist
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@health.local', 'admin123')
            self.stdout.write('Created admin user')

        # create a few patients
        for i in range(1, 6):
            name = f"Test Patient {i}"
            patient, created = Patient.objects.get_or_create(
                name=name,
                defaults={
                    'age': random.randint(20, 80),
                    'gender': random.choice(['M', 'F']),
                    'address': f'123 Demo St Apt {i}',
                    'phone': f'555-010{i}',
                    'location': 'Demo City',
                    'smoking_status': random.choice(['yes', 'no']),
                }
            )
            if created:
                self.stdout.write(f'Created patient {patient}')

            # random risk score
            score = random.randint(0, 100)
            level = 'LOW'
            if score >= 85:
                level = 'CRITICAL'
            elif score >= 60:
                level = 'HIGH'
            elif score >= 30:
                level = 'MEDIUM'
            RiskScore.objects.update_or_create(
                patient=patient,
                defaults={'risk_score': score, 'risk_level': level, 'risk_factors': {}}
            )

            Consent.objects.update_or_create(
                patient=patient,
                defaults={'data_sharing_approved': True}
            )
        # create some notifications for admin
        admin = User.objects.filter(is_superuser=True).first()
        for j in range(1, 4):
            Notification.objects.create(
                user=admin,
                alert_type='HIGH_RISK',
                message=f'Demo alert {j}',
                priority='HIGH'
            )

        # simple resource allocation entries
        ResourceAllocation.objects.update_or_create(
            location='Central Hospital',
            resource_type='BEDS',
            defaults={'current_available': 50, 'predicted_required': 45, 'forecast_date': datetime.now().date(), 'confidence_level': 0.9}
        )
        ResourceAllocation.objects.update_or_create(
            location='West Clinic',
            resource_type='BEDS',
            defaults={'current_available': 10, 'predicted_required': 25, 'forecast_date': datetime.now().date(), 'confidence_level': 0.7}
        )

        self.stdout.write(self.style.SUCCESS('Demo data seeding complete!'))