from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    path('builder/', views.report_builder_view, name='builder'),
    path('generate/', views.generate_report, name='generate'),
    path('my-reports/', views.my_reports_view, name='my_reports'),
]
