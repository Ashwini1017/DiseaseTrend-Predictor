"""
Advanced ML utilities for disease surveillance and prediction
Includes: Risk scoring, Anomaly detection, Disease forecasting, Symptom prediction
"""

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import GaussianNB
from scipy import stats
from django.conf import settings
import joblib
import os
from datetime import datetime, timedelta
from patients.models import Patient, DiseaseRecord
import warnings
warnings.filterwarnings('ignore')


class RiskScoringEngine:
    """Calculate patient risk scores (0-100) based on multiple factors"""
    
    def __init__(self):
        self.scaler = StandardScaler()
        self.model_path = os.path.join(settings.ML_MODELS_DIR, 'risk_model.pkl')
    
    def calculate_risk_score(self, patient):
        """
        Calculate comprehensive risk score for a patient
        Factors:
        - Age (older = higher risk)
        - Disease count
        - Severity of diseases
        - BMI (abnormal = higher risk)
        - Medical history presence
        - Smoking status
        """
        risk_factors = {}
        
        # Age factor (0-25 points)
        age = patient.age or 0
        if age < 18:
            risk_factors['age'] = 0
        elif age < 30:
            risk_factors['age'] = 5
        elif age < 50:
            risk_factors['age'] = 10
        elif age < 70:
            risk_factors['age'] = 20
        else:
            risk_factors['age'] = 25
        
        # Disease count factor (0-20 points)
        disease_count = patient.diseaserecord_set.count()
        risk_factors['disease_count'] = min(disease_count * 2, 20)
        
        # Disease severity factor (0-25 points)
        diseases = patient.diseaserecord_set.all()
        severity_scores = {
            'mild': 2,
            'moderate': 5,
            'severe': 10
        }
        severity_total = sum(severity_scores.get(d.severity, 0) for d in diseases)
        risk_factors['severity'] = min(severity_total, 25)
        
        # BMI factor (0-15 points)
        bmi = patient.bmi or 0
        if 18.5 <= bmi <= 24.9:
            risk_factors['bmi'] = 0
        elif 25 <= bmi <= 29.9:
            risk_factors['bmi'] = 5
        elif bmi >= 30:
            risk_factors['bmi'] = 15
        else:
            risk_factors['bmi'] = 10
        
        # Medical history (0-10 points)
        risk_factors['medical_history'] = 10 if patient.medical_history else 0
        
        # Smoking status (0-5 points)
        risk_factors['smoking'] = 5 if patient.smoking_status == 'yes' else 0
        
        # Calculate total score
        total_score = sum(risk_factors.values())
        total_score = min(max(total_score, 0), 100)  # Clamp to 0-100
        
        # Determine risk level
        if total_score < 30:
            risk_level = 'LOW'
        elif total_score < 60:
            risk_level = 'MEDIUM'
        elif total_score < 85:
            risk_level = 'HIGH'
        else:
            risk_level = 'CRITICAL'
        
        return int(total_score), risk_level, risk_factors
    
    def batch_calculate(self, patients=None):
        """Calculate risk scores for all or specified patients"""
        if patients is None:
            patients = Patient.objects.all()
        
        results = []
        for patient in patients:
            score, level, factors = self.calculate_risk_score(patient)
            results.append({
                'patient': patient,
                'score': score,
                'level': level,
                'factors': factors
            })
        
        return results


class AnomalyDetectionEngine:
    """Detect unusual disease patterns using isolation forest and z-score methods"""
    
    def __init__(self):
        self.isolation_forest = IsolationForest(contamination=0.1, random_state=42)
        self.model_path = os.path.join(settings.ML_MODELS_DIR, 'anomaly_model.pkl')
    
    def zscore_anomaly_detection(self, disease_name, window_days=30):
        """
        Use Z-score method to detect anomalies
        Detects when case count is >2 standard deviations from mean
        """
        cutoff_date = datetime.now() - timedelta(days=window_days)
        records = DiseaseRecord.objects.filter(
            disease_name=disease_name,
            diagnosis_date__gte=cutoff_date
        )
        
        # Group by date and count
        daily_counts = []
        for date in pd.date_range(cutoff_date, datetime.now(), freq='D'):
            count = records.filter(diagnosis_date__date=date.date()).count()
            daily_counts.append(count)
        
        if len(daily_counts) < 3:
            return []
        
        # Calculate z-scores
        mean = np.mean(daily_counts)
        std = np.std(daily_counts)
        
        if std == 0:
            return []
        
        # Find anomalies (z-score > 2)
        anomalies = []
        for i, count in enumerate(daily_counts):
            z_score = (count - mean) / std
            if abs(z_score) > 2:
                anomaly_score = min(abs(z_score) / 5, 1.0)  # Normalize to 0-1
                anomalies.append({
                    'index': i,
                    'count': count,
                    'z_score': z_score,
                    'anomaly_score': anomaly_score,
                    'severity': 'high' if anomaly_score > 0.7 else 'medium'
                })
        
        return anomalies
    
    def isolation_forest_detection(self, disease_name, window_days=90):
        """
        Use Isolation Forest to detect contextual anomalies
        More sophisticated than z-score, considers multiple features
        """
        cutoff_date = datetime.now() - timedelta(days=window_days)
        records = DiseaseRecord.objects.filter(
            disease_name=disease_name,
            diagnosis_date__gte=cutoff_date
        )
        
        if records.count() < 10:
            return []
        
        # Create feature matrix
        dates = []
        cases = []
        severity_levels = {'mild': 1, 'moderate': 2, 'severe': 3}
        severities = []
        
        for r in records:
            dates.append(r.diagnosis_date)
            severities.append(severity_levels.get(r.severity, 1))
            cases.append(1)
        
        df = pd.DataFrame({
            'day_of_week': [d.weekday() for d in dates],
            'day_of_month': [d.day for d in dates],
            'severity': severities
        })
        
        # Add rolling averages
        df['case_count_rolling'] = pd.Series(cases).rolling(7, center=True).mean().fillna(0)
        
        # Normalize
        X = self.scaler.fit_transform(df)
        
        # Detect anomalies
        predictions = self.isolation_forest.fit_predict(X)
        
        anomalies = []
        for idx, pred in enumerate(predictions):
            if pred == -1:  # Anomaly
                anomalies.append({
                    'date': dates[idx],
                    'severity': severities[idx],
                    'anomaly_score': 0.8
                })
        
        return anomalies


class SymptomPredictionEngine:
    """Predict disease probability from symptoms using Naive Bayes"""
    
    def __init__(self):
        self.model_path = os.path.join(settings.ML_MODELS_DIR, 'symptom_model.pkl')
        self.symptom_disease_map = {
            'fever': ['COVID-19', 'Influenza', 'Malaria', 'Dengue', 'Typhoid'],
            'cough': ['COVID-19', 'Tuberculosis', 'Asthma', 'Pneumonia'],
            'headache': ['COVID-19', 'Dengue', 'Malaria', 'Meningitis'],
            'fatigue': ['COVID-19', 'Tuberculosis', 'HIV', 'Anemia'],
            'difficulty_breathing': ['COVID-19', 'Asthma', 'Pneumonia', 'Tuberculosis'],
            'chest_pain': ['COVID-19', 'Pneumonia', 'Heart Disease'],
            'sore_throat': ['COVID-19', 'Influenza', 'Strep Throat'],
        }
    
    def predict_disease_probability(self, symptoms):
        """
        Predict disease probability from a list of symptoms
        Returns ordered list of diseases with confidence scores
        """
        if not symptoms:
            return {}
        
        symptoms = [s.lower() for s in symptoms]
        disease_scores = {}
        
        for symptom in symptoms:
            if symptom in self.symptom_disease_map:
                for disease in self.symptom_disease_map[symptom]:
                    disease_scores[disease] = disease_scores.get(disease, 0) + 1
        
        # Normalize scores to 0-100
        if disease_scores:
            max_score = max(disease_scores.values())
            disease_probs = {
                disease: int((score / max_score) * 100)
                for disease, score in sorted(disease_scores.items(), key=lambda x: x[1], reverse=True)
            }
            return disease_probs
        
        return {}
    
    def top_predictions(self, symptoms, top_k=3):
        """Get top K disease predictions"""
        probs = self.predict_disease_probability(symptoms)
        return dict(list(probs.items())[:top_k])


class SeasonalForecastingEngine:
    """Analyze seasonal patterns and forecast seasonal disease trends"""
    
    def __init__(self):
        pass
    
    def get_seasonal_pattern(self, disease_name, years=2):
        """Identify seasonal patterns for a disease"""
        cutoff_date = datetime.now() - timedelta(days=365 * years)
        records = DiseaseRecord.objects.filter(
            disease_name=disease_name,
            diagnosis_date__gte=cutoff_date
        )
        
        # Group by month
        monthly_counts = {}
        for record in records:
            month = record.diagnosis_date.month
            monthly_counts[month] = monthly_counts.get(month, 0) + 1
        
        # Calculate average per month (if multiple years)
        if monthly_counts:
            avg_counts = {k: v / years for k, v in monthly_counts.items()}
            return avg_counts
        
        return {}
    
    def predict_seasonal_surge(self, disease_name, months_ahead=3):
        """Predict if disease will surge in next months based on seasonal pattern"""
        seasonal_pattern = self.get_seasonal_pattern(disease_name)
        
        if not seasonal_pattern:
            return {}
        
        current_month = datetime.now().month
        predictions = {}
        
        for i in range(1, months_ahead + 1):
            future_month = ((current_month + i - 1) % 12) + 1
            avg_cases = seasonal_pattern.get(future_month, 0)
            month_name = datetime(2024, future_month, 1).strftime('%B')
            
            predictions[month_name] = {
                'predicted_cases': int(avg_cases),
                'surge_probability': min((avg_cases / (sum(seasonal_pattern.values()) / 12)) if seasonal_pattern else 0, 1.0)
            }
        
        return predictions


# Initialize engines
risk_engine = RiskScoringEngine()
anomaly_engine = AnomalyDetectionEngine()
symptom_engine = SymptomPredictionEngine()
seasonal_engine = SeasonalForecastingEngine()
