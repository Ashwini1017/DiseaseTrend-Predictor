from django.db import models
from django.utils import timezone
from decimal import Decimal


class Hospital(models.Model):
    """Hospital model to store hospital information"""
    name = models.CharField(max_length=200, help_text="Hospital name")
    address = models.TextField(blank=True, help_text="Hospital address")
    phone = models.CharField(max_length=20, blank=True, help_text="Hospital phone number")
    email = models.EmailField(blank=True, help_text="Hospital email")
    location = models.CharField(max_length=200, blank=True, help_text="City/Location")
    is_active = models.BooleanField(default=True, help_text="Whether hospital is active")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Hospitals"


class Patient(models.Model):
    GENDER_CHOICES = [("M", "Male"), ("F", "Female"), ("O", "Other")]
    SMOKING_CHOICES = [("yes", "Yes"), ("no", "No")]
    BLOOD_TYPE_CHOICES = [("O+", "O+"), ("O-", "O-"), ("A+", "A+"), ("A-", "A-"), 
                           ("B+", "B+"), ("B-", "B-"), ("AB+", "AB+"), ("AB-", "AB-")]

    # Basic Information
    name = models.CharField(max_length=200)
    age = models.PositiveIntegerField(default=18)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES)
    date_of_birth = models.DateField(null=True, blank=True)
    
    # Contact Information
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    
    # Address Information
    location = models.CharField(max_length=200, default="Unknown")
    address = models.TextField(blank=True)
    
    # Health Information
    blood_type = models.CharField(max_length=3, choices=BLOOD_TYPE_CHOICES, blank=True)
    smoking_status = models.CharField(max_length=3, choices=SMOKING_CHOICES)
    bmi = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    height = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, help_text="Height in cm")
    weight = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, help_text="Weight in kg")
    
    # Medical History
    medical_history = models.TextField(blank=True, help_text="Previous medical conditions and treatments")
    allergies = models.TextField(blank=True, help_text="Known allergies")
    current_medications = models.TextField(blank=True, help_text="Current medications")
    
    # Emergency Contact
    emergency_contact_name = models.CharField(max_length=200, blank=True)
    emergency_contact_phone = models.CharField(max_length=20, blank=True)
    emergency_contact_relation = models.CharField(max_length=100, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.id})"

    class Meta:
        ordering = ["-created_at"]


class DiseaseRecord(models.Model):
    VISIT_CHOICES = [("OPD", "OPD"), ("IPD", "IPD")]
    SEVERITY_CHOICES = [("mild", "Mild"), ("moderate", "Moderate"), ("severe", "Severe")]

    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name="disease_records")
    disease_name = models.CharField(max_length=200)
    diagnosis_date = models.DateField(default=timezone.now)
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES)
    visit_type = models.CharField(max_length=3, choices=VISIT_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.disease_name} - {self.patient.name}"

    class Meta:
        ordering = ["-diagnosis_date"]


class Appointment(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ]

    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name="appointments")
    doctor = models.ForeignKey("accounts.Profile", on_delete=models.SET_NULL, null=True, blank=True, related_name="appointments_as_doctor", limit_choices_to={"role": "doctor"})
    hospital = models.ForeignKey(Hospital, on_delete=models.SET_NULL, null=True, blank=True, related_name="appointments", help_text="Hospital")
    appointment_date = models.DateField()
    appointment_time = models.TimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    reason = models.TextField(blank=True, help_text="Reason for appointment")
    notes = models.TextField(blank=True, help_text="Doctor's notes")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Appointment: {self.patient.name} - {self.appointment_date} at {self.appointment_time}"
    
    def get_hospital_name(self):
        """Get the hospital name as a string"""
        return self.hospital.name if self.hospital else ""
    
    def get_doctor_name(self):
        """Get the doctor name"""
        if self.doctor:
            return self.doctor.user.get_full_name() or self.doctor.user.username
        return ""
    
    def get_doctor_specialization(self):
        """Get the doctor specialization"""
        return self.doctor.specialization if self.doctor and self.doctor.specialization else ""

    class Meta:
        ordering = ["-appointment_date", "-appointment_time"]
        unique_together = ("patient", "doctor", "appointment_date", "appointment_time")
