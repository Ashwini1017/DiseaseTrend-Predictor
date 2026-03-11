from django.contrib import admin
from .models import Patient, DiseaseRecord, Appointment

@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "age", "gender", "location", "created_at")
    search_fields = ("name", "location")
    list_filter = ("gender", "smoking_status", "created_at")

@admin.register(DiseaseRecord)
class DiseaseRecordAdmin(admin.ModelAdmin):
    list_display = ("patient", "disease_name", "diagnosis_date", "severity", "visit_type", "created_at")
    list_filter = ("diagnosis_date", "severity", "visit_type", "disease_name")
    search_fields = ("patient__name", "disease_name")


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("id", "patient", "doctor", "appointment_date", "appointment_time", "status", "created_at")
    list_filter = ("status", "appointment_date", "hospital")
    search_fields = ("patient__name", "doctor__user__username", "hospital")
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        ("Patient & Doctor", {
            "fields": ("patient", "doctor")
        }),
        ("Appointment Details", {
            "fields": ("hospital", "appointment_date", "appointment_time", "reason")
        }),
        ("Status & Notes", {
            "fields": ("status", "notes")
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",)
        }),
    )
