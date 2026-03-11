# Appointment Management - Navigation & Template Integration Guide

## Quick Links for Templates

### For Patients

Add these links to your patient navigation or dashboard:

```html
<!-- View My Appointments -->
<a href="{% url 'patients:view_my_appointments' %}" class="btn btn-primary">
    <i class="fas fa-calendar"></i> My Appointments
</a>

<!-- Book New Appointment -->
<a href="{% url 'patients:book_appointment' %}" class="btn btn-success">
    <i class="fas fa-plus"></i> Book Appointment
</a>

<!-- Cancel Appointment (in appointment detail) -->
<a href="{% url 'patients:cancel_appointment' appointment.id %}" class="btn btn-danger">
    <i class="fas fa-times"></i> Cancel
</a>
```

### For Doctors

Add these links to your doctor dashboard:

```html
<!-- View Appointment Schedule -->
<a href="{% url 'patients:doctor_appointments' %}" class="btn btn-primary">
    <i class="fas fa-stethoscope"></i> My Appointments
</a>

<!-- Approve Pending Appointment (in list) -->
<a href="{% url 'patients:approve_appointment' appointment.id %}" class="btn btn-success">
    <i class="fas fa-check"></i> Approve
</a>

<!-- Complete Appointment (in list) -->
<a href="{% url 'patients:complete_appointment' appointment.id %}" class="btn btn-info">
    <i class="fas fa-check-circle"></i> Complete
</a>
```

### For Admins

Add these links to your admin dashboard:

```html
<!-- View All Appointments -->
<a href="{% url 'patients:admin_all_appointments' %}" class="btn btn-dark">
    <i class="fas fa-list"></i> All Appointments
</a>
```

---

## Navigation Menu Integration Example

### Patient Navigation Menu

```html
<div class="navbar-nav">
    <a class="nav-link" href="{% url 'patients:my_profile' %}">My Profile</a>
    <a class="nav-link" href="{% url 'patients:view_my_appointments' %}">
        My Appointments
        {% if pending_count %}
            <span class="badge badge-warning">{{ pending_count }}</span>
        {% endif %}
    </a>
    <a class="nav-link" href="{% url 'patients:book_appointment' %}">Book Appointment</a>
</div>
```

### Doctor Navigation Menu

```html
<div class="navbar-nav">
    <a class="nav-link" href="{% url 'patients:doctor_appointments' %}">
        My Schedule
        {% if pending_appointments %}
            <span class="badge badge-danger">{{ pending_appointments }}</span>
        {% endif %}
    </a>
</div>
```

### Admin Navigation Menu

```html
<div class="navbar-nav">
    <a class="nav-link" href="{% url 'patients:patient_list' %}">Patients</a>
    <a class="nav-link" href="{% url 'patients:admin_all_appointments' %}">
        Appointments
        <span class="badge badge-info">{{ total_appointments }}</span>
    </a>
</div>
```

---

## Dashboard Card Examples

### Patient Dashboard Card

```html
<div class="card">
    <div class="card-header bg-primary text-white">
        <h5 class="mb-0">Upcoming Appointments</h5>
    </div>
    <div class="card-body">
        {% for appointment in patient.appointments.all|slice:":3" %}
            <div class="appointment-item mb-3 pb-3 border-bottom">
                <p class="mb-1">
                    <strong>{{ appointment.get_status_display }}</strong>
                    <span class="badge badge-{{ appointment.status|lower }}">{{ appointment.status }}</span>
                </p>
                <p class="mb-1">
                    <i class="fas fa-calendar"></i> 
                    {{ appointment.appointment_date|date:"M d, Y" }} 
                    at {{ appointment.appointment_time|time:"H:i" }}
                </p>
                <p class="mb-0 text-muted">
                    <small>{{ appointment.hospital }}</small>
                </p>
            </div>
        {% endfor %}
        <a href="{% url 'patients:view_my_appointments' %}" class="btn btn-primary btn-sm">
            View All
        </a>
    </div>
</div>
```

### Doctor Dashboard Card

```html
<div class="card">
    <div class="card-header bg-primary text-white">
        <h5 class="mb-0">Pending Approvals</h5>
    </div>
    <div class="card-body">
        {% for appointment in doctor.appointments_as_doctor.filter:status="pending" %}
            <div class="appointment-item mb-3">
                <p class="mb-1">
                    <strong>{{ appointment.patient.name }}</strong>
                </p>
                <p class="mb-1 text-muted">
                    {{ appointment.appointment_date|date:"M d" }} at {{ appointment.appointment_time|time:"H:i" }}
                </p>
                <a href="{% url 'patients:approve_appointment' appointment.id %}" 
                   class="btn btn-sm btn-success">
                    Approve
                </a>
            </div>
        {% endfor %}
        <a href="{% url 'patients:doctor_appointments' %}?status=pending" class="btn btn-primary btn-sm">
            View All Pending
        </a>
    </div>
</div>
```

### Admin Dashboard Card

```html
<div class="card">
    <div class="card-header bg-dark text-white">
        <h5 class="mb-0">Appointment Statistics</h5>
    </div>
    <div class="card-body">
        <div class="row">
            <div class="col-md-3 text-center">
                <h6>Total</h6>
                <h4>{{ total_appointments }}</h4>
            </div>
            <div class="col-md-3 text-center">
                <h6>Pending</h6>
                <h4 class="text-warning">{{ pending_appointments }}</h4>
            </div>
            <div class="col-md-3 text-center">
                <h6>Approved</h6>
                <h4 class="text-success">{{ approved_appointments }}</h4>
            </div>
            <div class="col-md-3 text-center">
                <h6>Completed</h6>
                <h4 class="text-info">{{ completed_appointments }}</h4>
            </div>
        </div>
        <a href="{% url 'patients:admin_all_appointments' %}" class="btn btn-dark btn-block mt-3">
            View All
        </a>
    </div>
</div>
```

---

## Context Variables to Pass from Views

To enhance your dashboard, pass these context variables from your dashboard views:

```python
# In base view (e.g., dashboard view)
from django.db.models import Q

# For Patient dashboard
patient = Patient.objects.get(email=request.user.email)
context = {
    'upcoming_appointments': patient.appointments.filter(
        appointment_date__gte=timezone.now()
    ).order_by('appointment_date')[:3],
    'pending_count': patient.appointments.filter(status='pending').count(),
}

# For Doctor dashboard
doctor_profile = request.user.profile
context = {
    'pending_appointments': doctor_profile.appointments_as_doctor.filter(status='pending'),
    'today_appointments': doctor_profile.appointments_as_doctor.filter(
        appointment_date=timezone.now().date()
    ),
    'pending_approvals_count': doctor_profile.appointments_as_doctor.filter(status='pending').count(),
}

# For Admin dashboard
context = {
    'total_appointments': Appointment.objects.count(),
    'pending_appointments': Appointment.objects.filter(status='pending').count(),
    'approved_appointments': Appointment.objects.filter(status='approved').count(),
    'completed_appointments': Appointment.objects.filter(status='completed').count(),
    'cancelled_appointments': Appointment.objects.filter(status='cancelled').count(),
}
```

---

## Status Badge Styling

```html
<!-- Pending (Warning) -->
<span class="badge bg-warning">Pending</span>

<!-- Approved (Success) -->
<span class="badge bg-success">Approved</span>

<!-- Completed (Info) -->
<span class="badge bg-info">Completed</span>

<!-- Cancelled (Danger) -->
<span class="badge bg-danger">Cancelled</span>
```

---

## Conditional Display Examples

```html
<!-- Show action buttons based on status -->
{% if appointment.status == "pending" %}
    <a href="{% url 'patients:cancel_appointment' appointment.id %}" class="btn btn-sm btn-danger">
        Cancel
    </a>
{% elif appointment.status == "approved" %}
    <p class="text-success">Approved!</p>
{% elif appointment.status == "completed" %}
    <p class="text-info">Attended</p>
{% elif appointment.status == "cancelled" %}
    <p class="text-danger">Cancelled</p>
{% endif %}
```

---

## Partial Template Examples

### Appointment List Snippet

```html
{% for appointment in appointments %}
    <div class="list-group-item">
        <div class="d-flex justify-content-between align-items-start">
            <div>
                <h6 class="mb-1">
                    {{ appointment.doctor.user.get_full_name }}
                    <span class="badge badge-{{ appointment.status|lower }}">
                        {{ appointment.get_status_display }}
                    </span>
                </h6>
                <p class="mb-1 text-muted">
                    <small>
                        <i class="fas fa-calendar"></i> {{ appointment.appointment_date|date:"M d, Y" }}
                        <i class="fas fa-clock"></i> {{ appointment.appointment_time|time:"H:i" }}
                    </small>
                </p>
                <p class="mb-0 text-muted">
                    <small>{{ appointment.hospital }}</small>
                </p>
            </div>
            <a href="#" class="btn btn-sm btn-outline-primary">View</a>
        </div>
    </div>
{% endfor %}
```

---

## API Serialization (for REST API)

If you want to expose appointments via API:

```python
# In api/serializers.py
from rest_framework import serializers
from patients.models import Appointment

class AppointmentSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.name', read_only=True)
    doctor_name = serializers.CharField(source='doctor.user.get_full_name', read_only=True)
    
    class Meta:
        model = Appointment
        fields = [
            'id', 'patient', 'patient_name', 'doctor', 'doctor_name',
            'hospital', 'appointment_date', 'appointment_time',
            'status', 'reason', 'notes', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']
```

---

## Testing Examples

```python
# In test_views.py or test_appointments.py

def test_patient_book_appointment(self):
    patient = Patient.objects.first()
    doctor = Profile.objects.filter(role='doctor').first()
    
    response = self.client.post(reverse('patients:book_appointment'), {
        'doctor': doctor.id,
        'hospital': 'General Hospital',
        'appointment_date': '2026-03-15',
        'appointment_time': '10:00',
        'reason': 'Regular checkup'
    })
    
    self.assertEqual(response.status_code, 302)  # Redirect on success
    self.assertTrue(Appointment.objects.filter(
        patient=patient,
        status='pending'
    ).exists())

def test_doctor_approve_appointment(self):
    appointment = Appointment.objects.filter(status='pending').first()
    
    response = self.client.post(
        reverse('patients:approve_appointment', args=[appointment.id]),
        {'status': 'approved', 'notes': 'Confirmed'}
    )
    
    appointment.refresh_from_db()
    self.assertEqual(appointment.status, 'approved')
```

---

## Integration Checklist

- [ ] Add appointment links to patient navigation
- [ ] Add appointment links to doctor navigation
- [ ] Add appointment management to admin dashboard
- [ ] Update base template navigation menus
- [ ] Add context variables to dashboard views
- [ ] Test patient appointment booking
- [ ] Test doctor approval workflow
- [ ] Test admin viewing all appointments
- [ ] Test status filtering
- [ ] Test pagination
- [ ] Verify role-based access control
- [ ] Add email notification template (optional)
- [ ] Update user documentation

---

**Reference Date:** March 8, 2026
