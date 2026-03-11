from django import forms
from .models import Patient, DiseaseRecord, Appointment, Hospital
from accounts.models import Profile

class PatientForm(forms.ModelForm):
    class Meta:
        model = Patient
        fields = ["name", "age", "date_of_birth", "gender", "phone", "email", "location", 
                  "address", "blood_type", "smoking_status", "bmi", "height", "weight",
                  "medical_history", "allergies", "current_medications",
                  "emergency_contact_name", "emergency_contact_phone", "emergency_contact_relation"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Full Name"}),
            "age": forms.NumberInput(attrs={"class": "form-control"}),
            "date_of_birth": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "gender": forms.Select(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control", "placeholder": "+1-234-567-8900"}),
            "email": forms.EmailInput(attrs={"class": "form-control", "placeholder": "email@example.com"}),
            "location": forms.TextInput(attrs={"class": "form-control", "placeholder": "City/Town"}),
            "address": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Street Address"}),
            "blood_type": forms.Select(attrs={"class": "form-control"}),
            "smoking_status": forms.Select(attrs={"class": "form-control"}),
            "bmi": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "height": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "placeholder": "in cm"}),
            "weight": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "placeholder": "in kg"}),
            "medical_history": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "allergies": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
            "current_medications": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "emergency_contact_name": forms.TextInput(attrs={"class": "form-control"}),
            "emergency_contact_phone": forms.TextInput(attrs={"class": "form-control"}),
            "emergency_contact_relation": forms.TextInput(attrs={"class": "form-control"}),
        }

class DiseaseRecordForm(forms.ModelForm):
    class Meta:
        model = DiseaseRecord
        fields = ["disease_name", "diagnosis_date", "severity", "visit_type"]
        widgets = {
            "disease_name": forms.TextInput(attrs={"class": "form-control"}),
            "diagnosis_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "severity": forms.Select(attrs={"class": "form-control"}),
            "visit_type": forms.Select(attrs={"class": "form-control"}),
        }


class AppointmentForm(forms.ModelForm):
    # Add time period selection (AM/PM)
    time_period = forms.ChoiceField(
        choices=[("AM", "AM"), ("PM", "PM")],
        widget=forms.Select(attrs={"class": "form-control"}),
        label="Time Period",
        required=True
    )
    
    class Meta:
        model = Appointment
        fields = ["hospital", "doctor", "appointment_date", "appointment_time", "reason"]
        widgets = {
            "hospital": forms.Select(attrs={"class": "form-control"}),
            "doctor": forms.Select(attrs={"class": "form-control"}),
            "appointment_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "appointment_time": forms.TimeInput(attrs={"type": "time", "class": "form-control", "placeholder": "HH:MM"}),
            "reason": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Reason for appointment"}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Customize hospital queryset
        self.fields['hospital'].queryset = Hospital.objects.filter(is_active=True).order_by('name')
        self.fields['hospital'].empty_label = "-- Select Hospital --"
        
        # Customize doctor queryset to show doctors with specialization
        self.fields['doctor'].queryset = Profile.objects.filter(role='doctor').select_related('user', 'hospital').order_by('user__first_name', 'user__last_name')
        self.fields['doctor'].empty_label = "-- Select Doctor --"
        
        # Add placeholder help text
        self.fields['hospital'].help_text = "Select the hospital where you want to book the appointment"
        self.fields['doctor'].help_text = "Select your preferred doctor"
        
        # Set default time period based on current time
        from datetime import datetime
        current_hour = datetime.now().hour
        default_period = "PM" if current_hour >= 12 else "AM"
        self.fields['time_period'].initial = default_period
    
    def clean(self):
        cleaned_data = super().clean()
        appointment_time = cleaned_data.get('appointment_time')
        time_period = cleaned_data.get('time_period')
        
        if appointment_time and time_period:
            # Handle case where time comes as string from HTML input
            from datetime import time
            if isinstance(appointment_time, str):
                # Parse time string "HH:MM" format
                time_parts = appointment_time.split(':')
                hour = int(time_parts[0])
                minute = int(time_parts[1]) if len(time_parts) > 1 else 0
            else:
                # Already a time object
                hour = appointment_time.hour
                minute = appointment_time.minute
            
            # Convert 12-hour format to 24-hour format
            if time_period == "PM" and hour != 12:
                hour += 12
            elif time_period == "AM" and hour == 12:
                hour = 0
            
            cleaned_data['appointment_time'] = time(hour, minute)
        
        return cleaned_data


class AppointmentApprovalForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ["status", "notes"]
        widgets = {
            "status": forms.Select(attrs={"class": "form-control"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Doctor's notes"}),
        }

