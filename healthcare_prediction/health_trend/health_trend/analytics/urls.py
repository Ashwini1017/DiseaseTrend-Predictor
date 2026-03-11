from django.urls import path
from . import views

app_name = "analytics"

urlpatterns = [
    path("dashboard/", views.dashboard, name="dashboard"),
    path("analytics/", views.analytics_view, name="analytics"),
    path("map/", views.map_view, name="map"),
    path("patient-details/", views.patient_details, name="patient_details"),
    path("disease-records/", views.disease_records_view, name="disease_records"),
    path("risk-analysis/", views.risk_analysis_view, name="risk_analysis"),
]
