from django.db import models
from django.contrib.auth.models import User

class Profile(models.Model):
    ROLE_CHOICES = [
        ("admin", "Admin"),
        ("doctor", "Doctor"),
        ("analyst", "Analyst"),
        ("patient", "Patient"),
    ]
    
    SPECIALIZATION_CHOICES = [
        ("General Physician", "General Physician"),
        ("Cardiology", "Cardiology"),
        ("Diabetes Specialist", "Diabetes Specialist"),
        ("Malaria Specialist", "Malaria Specialist"),
        ("Dental Specialist", "Dental Specialist"),
        ("Neurology", "Neurology"),
        ("Orthopedics", "Orthopedics"),
        ("Pediatrics", "Pediatrics"),
        ("Dermatology", "Dermatology"),
        ("Ophthalmology", "Ophthalmology"),
        ("ENT", "ENT"),
        ("Psychiatry", "Psychiatry"),
        ("Gynecology", "Gynecology"),
        ("Urology", "Urology"),
        ("Oncology", "Oncology"),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="patient")
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    # New fields for doctor specialization and hospital assignment
    specialization = models.CharField(max_length=100, choices=SPECIALIZATION_CHOICES, blank=True, help_text="Doctor's specialization")
    hospital = models.ForeignKey("patients.Hospital", on_delete=models.SET_NULL, null=True, blank=True, related_name="doctors")

    def __str__(self):
        # For doctors, show name with specialization
        if self.role == 'doctor' and self.specialization:
            return f"Dr. {self.user.get_full_name() or self.user.username} - {self.specialization}"
        elif self.role == 'doctor':
            return f"Dr. {self.user.get_full_name() or self.user.username}"
        return f"{self.user.username} - {self.role}"
    
    def get_display_name(self):
        """Get a formatted display name for the profile"""
        if self.role == 'doctor':
            name = self.user.get_full_name() or self.user.username
            if self.specialization:
                return f"Dr. {name} – {self.specialization}"
            return f"Dr. {name}"
        return f"{self.user.username} - {self.role}"
    
    class Meta:
        verbose_name_plural = "Profiles"
