from django.urls import path
from . import views

app_name = "patients"

urlpatterns = [
    path("add/", views.add_patient, name="add_patient"),
    path("list/", views.patient_list, name="patient_list"),
    path("<int:pk>/details/", views.patient_detail, name="patient_detail"),
    path("upload/", views.upload_patient_data, name="upload"),
    path("my-profile/", views.my_profile, name="my_profile"),
    
    # Appointment Management - Patient
    path("appointments/book/", views.book_appointment, name="book_appointment"),
    path("appointments/my/", views.view_my_appointments, name="view_my_appointments"),
    path("appointments/<int:pk>/cancel/", views.cancel_appointment, name="cancel_appointment"),
    
    # Appointment Management - Doctor
    path("appointments/doctor/", views.doctor_appointments, name="doctor_appointments"),
    path("appointments/<int:pk>/approve/", views.approve_appointment, name="approve_appointment"),
    path("appointments/<int:pk>/complete/", views.complete_appointment, name="complete_appointment"),
    
    # Appointment Management - Admin
    path("appointments/admin/all/", views.admin_all_appointments, name="admin_all_appointments"),
]
