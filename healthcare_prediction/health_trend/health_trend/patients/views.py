from django.shortcuts import render, redirect, get_object_or_404
from .forms import PatientForm, DiseaseRecordForm, AppointmentForm, AppointmentApprovalForm
from .models import Patient, DiseaseRecord, Appointment
from accounts.utils import role_required
from accounts.models import Profile
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.core.paginator import Paginator
from django.db.models import Q
import pandas as pd
from django.contrib import messages

@login_required
@role_required(allowed_roles=("admin", "doctor"))
def add_patient(request):
    if request.method == "POST":
        form = PatientForm(request.POST)
        if form.is_valid():
            patient = form.save()
            messages.success(request, f"Patient {patient.name} added successfully!")
            return redirect("patients:patient_list")
    else:
        form = PatientForm()
    return render(request, "patients/add_patient.html", {"form": form})

@login_required
def patient_list(request):
    q_name = request.GET.get("name", "")
    q_location = request.GET.get("location", "")
    patients = Patient.objects.all().order_by("-created_at")
    
    if q_name:
        patients = patients.filter(name__icontains=q_name)
    if q_location:
        patients = patients.filter(location__icontains=q_location)

    paginator = Paginator(patients, 10)
    page = request.GET.get("page")
    patients_page = paginator.get_page(page)
    
    return render(request, "patients/patient_list.html", {
        "patients": patients_page, 
        "q_name": q_name, 
        "q_location": q_location
    })

@login_required
def patient_detail(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    records = patient.disease_records.all().order_by("-diagnosis_date")
    can_add = request.user.profile.role in ("admin", "doctor")
    
    if request.method == "POST" and can_add:
        form = DiseaseRecordForm(request.POST)
        if form.is_valid():
            rec = form.save(commit=False)
            rec.patient = patient
            rec.save()
            messages.success(request, "Disease record added successfully!")
            return redirect("patients:patient_detail", pk=pk)
    else:
        form = DiseaseRecordForm()
    
    return render(request, "patients/patient_detail.html", {
        "patient": patient, 
        "records": records, 
        "form": form, 
        "can_add": can_add
    })

@login_required
@role_required(allowed_roles=("admin", "doctor"))
def upload_patient_data(request):
    """
    Accept CSV/Excel with columns:
    name,age,gender,location,smoking_status,bmi,disease_name,diagnosis_date,severity,visit_type
    """
    if request.method == "POST" and request.FILES.get("file"):
        f = request.FILES['file']
        try:
            if f.name.endswith(".csv"):
                df = pd.read_csv(f)
            else:
                df = pd.read_excel(f)
        except Exception as e:
            messages.error(request, f"Unable to read file: {e}")
            return redirect("patients:patient_list")

        # Validate required columns
        expected = {"name", "age", "gender", "location", "smoking_status", "bmi", "disease_name", "diagnosis_date", "severity", "visit_type"}
        if not expected.issubset(set(df.columns)):
            messages.error(request, f"File missing required columns. Required: {', '.join(expected)}")
            return redirect("patients:patient_list")

        # Clean and convert types
        df = df.dropna(subset=["name", "disease_name"])
        df['age'] = pd.to_numeric(df['age'], errors='coerce').fillna(0).astype(int)
        df['bmi'] = pd.to_numeric(df['bmi'], errors='coerce').fillna(0.0)
        df['diagnosis_date'] = pd.to_datetime(df['diagnosis_date'], errors='coerce').dt.date

        # Save records
        created = 0
        for _, row in df.iterrows():
            patient, _ = Patient.objects.get_or_create(
                name=row['name'],
                age=row['age'],
                gender=row['gender'],
                location=row['location'],
                smoking_status=row['smoking_status'],
                bmi=row['bmi']
            )
            DiseaseRecord.objects.create(
                patient=patient,
                disease_name=row['disease_name'],
                diagnosis_date=row['diagnosis_date'],
                severity=row['severity'],
                visit_type=row['visit_type']
            )
            created += 1
        
        messages.success(request, f"Imported {created} records successfully!")
        return redirect("patients:patient_list")
    
    # GET request - render upload form
    return render(request, "patients/upload.html")


@login_required
def my_profile(request):
    """Patient's own profile view - shows their health records"""
    user = request.user
    
    # Check if user is a patient
    if user.profile.role != "patient":
        messages.error(request, "This page is only for patients.")
        return redirect("home")
    
    # Try to find patient by email or name match
    patient = Patient.objects.filter(email=user.email).first()
    
    if not patient:
        # Create a patient record if it doesn't exist
        try:
            patient = Patient.objects.create(
                name=user.get_full_name() or user.username,
                gender="O",
                smoking_status="no",
                email=user.email,
                phone=user.profile.phone if hasattr(user, 'profile') else ""
            )
            messages.info(request, "Your patient profile has been created. Your doctor will update your health information.")
        except Exception as e:
            messages.error(request, f"Error creating profile: {str(e)}")
            return redirect("home")
    
    records = patient.disease_records.all().order_by("-diagnosis_date")
    
    context = {
        'patient': patient,
        'records': records,
        'is_own_profile': True
    }
    return render(request, "patients/my_profile.html", context)


# ===================== APPOINTMENT MANAGEMENT VIEWS =====================

@login_required
@role_required(allowed_roles=("patient",))
def book_appointment(request):
    """Patient books an appointment"""
    user = request.user
    patient = Patient.objects.filter(email=user.email).first()
    
    if not patient:
        messages.error(request, "Patient profile not found.")
        return redirect("home")
    
    if request.method == "POST":
        form = AppointmentForm(request.POST)
        if form.is_valid():
            appointment = form.save(commit=False)
            appointment.patient = patient
            appointment.save()
            
            # Create notification for doctors/admins
            from alerts.models import Notification
            from django.contrib.auth.models import User
            doctors_and_admins = User.objects.filter(profile__role__in=['doctor', 'admin'])
            for user in doctors_and_admins:
                Notification.objects.create(
                    user=user,
                    title=f"New Appointment Request: {patient.name}",
                    message=f"Patient {patient.name} has booked an appointment for {appointment.appointment_date} at {appointment.appointment_time}. Reason: {appointment.reason}",
                    notification_type='info',
                )
            
            # Create notification for the patient confirming their booking
            patient_user = request.user
            Notification.objects.create(
                user=patient_user,
                title=f"Appointment Booked Successfully",
                message=f"Your appointment has been booked for {appointment.appointment_date} at {appointment.appointment_time}. Please wait for doctor approval.",
                notification_type='info',
            )
            
            messages.success(request, "Appointment booked successfully! Pending doctor approval.")
            return redirect("patients:view_my_appointments")
    else:
        form = AppointmentForm()
    
    return render(request, "patients/book_appointment.html", {"form": form})


@login_required
@role_required(allowed_roles=("patient",))
def view_my_appointments(request):
    """Patient views their appointments"""
    user = request.user
    patient = Patient.objects.filter(email=user.email).first()
    
    if not patient:
        messages.error(request, "Patient profile not found.")
        return redirect("home")
    
    appointments = patient.appointments.all().order_by("-appointment_date")
    
    return render(request, "patients/my_appointments.html", {
        "appointments": appointments
    })


@login_required
@role_required(allowed_roles=("patient",))
def cancel_appointment(request, pk):
    """Patient cancels an appointment"""
    appointment = get_object_or_404(Appointment, pk=pk)
    user = request.user
    patient = Patient.objects.filter(email=user.email).first()
    
    if appointment.patient != patient:
        messages.error(request, "You can only cancel your own appointments.")
        return redirect("patients:view_my_appointments")
    
    if appointment.status in ("completed", "cancelled"):
        messages.error(request, f"Cannot cancel a {appointment.status} appointment.")
        return redirect("patients:view_my_appointments")
    
    if request.method == "POST":
        appointment.status = "cancelled"
        appointment.save()
        
        # Create notification for doctor
        from alerts.models import Notification
        Notification.objects.create(
            user=appointment.doctor.user,
            title=f"Appointment Cancelled: {appointment.patient.name}",
            message=f"Patient {appointment.patient.name} has cancelled their appointment scheduled for {appointment.appointment_date} at {appointment.appointment_time}.",
            notification_type='warning',
        )
        
        messages.success(request, "Appointment cancelled successfully.")
        return redirect("patients:view_my_appointments")
    
    return render(request, "patients/cancel_appointment.html", {
        "appointment": appointment
    })


@login_required
@role_required(allowed_roles=("doctor",))
def doctor_appointments(request):
    """Doctor views their appointments with filters"""
    user = request.user
    
    try:
        doctor_profile = user.profile
    except:
        messages.error(request, "Doctor profile not found.")
        return redirect("home")
    
    appointments = Appointment.objects.filter(doctor=doctor_profile).order_by("-appointment_date")
    
    # Filter by status
    status_filter = request.GET.get("status", "")
    if status_filter:
        appointments = appointments.filter(status=status_filter)
    
    # Filter by date
    date_filter = request.GET.get("date", "")
    if date_filter:
        appointments = appointments.filter(appointment_date=date_filter)
    
    paginator = Paginator(appointments, 10)
    page = request.GET.get("page")
    appointments_page = paginator.get_page(page)
    
    return render(request, "patients/doctor_appointments.html", {
        "appointments": appointments_page,
        "status_filter": status_filter,
        "date_filter": date_filter
    })


@login_required
@role_required(allowed_roles=("doctor",))
def approve_appointment(request, pk):
    """Doctor approves an appointment"""
    appointment = get_object_or_404(Appointment, pk=pk)
    user = request.user
    
    if appointment.doctor != user.profile:
        messages.error(request, "You can only approve your own appointments.")
        return redirect("patients:doctor_appointments")
    
    if request.method == "POST":
        form = AppointmentApprovalForm(request.POST, instance=appointment)
        if form.is_valid():
            form.save()
            
            # Create notification for patient
            from alerts.models import Notification
            from django.contrib.auth.models import User
            try:
                patient_user = User.objects.get(email=appointment.patient.email)
                Notification.objects.create(
                    user=patient_user,
                    title=f"Appointment Approved: {appointment.appointment_date}",
                    message=f"Your appointment with Dr. {appointment.doctor.user.get_full_name()} on {appointment.appointment_date} at {appointment.appointment_time} has been approved.",
                    notification_type='info',
                )
            except User.DoesNotExist:
                # Patient user not found, skip notification
                pass
            
            messages.success(request, "Appointment approved successfully.")
            return redirect("patients:doctor_appointments")
    else:
        form = AppointmentApprovalForm(instance=appointment)
    
    return render(request, "patients/approve_appointment.html", {
        "appointment": appointment,
        "form": form
    })


@login_required
@role_required(allowed_roles=("doctor",))
def complete_appointment(request, pk):
    """Doctor marks appointment as completed"""
    appointment = get_object_or_404(Appointment, pk=pk)
    user = request.user
    
    if appointment.doctor != user.profile:
        messages.error(request, "You can only complete your own appointments.")
        return redirect("patients:doctor_appointments")
    
    if request.method == "POST":
        form = AppointmentApprovalForm(request.POST, instance=appointment)
        if form.is_valid():
            appointment = form.save(commit=False)
            appointment.status = "completed"
            appointment.save()
            
            # Create notification for patient
            from alerts.models import Notification
            from django.contrib.auth.models import User
            try:
                patient_user = User.objects.get(email=appointment.patient.email)
                Notification.objects.create(
                    user=patient_user,
                    title=f"Appointment Completed: {appointment.appointment_date}",
                    message=f"Your appointment with Dr. {appointment.doctor.user.get_full_name()} on {appointment.appointment_date} has been completed.",
                    notification_type='info',
                )
            except User.DoesNotExist:
                pass
            
            messages.success(request, "Appointment marked as completed.")
            return redirect("patients:doctor_appointments")
    else:
        form = AppointmentApprovalForm(instance=appointment)
    
    return render(request, "patients/complete_appointment.html", {
        "appointment": appointment,
        "form": form
    })


@login_required
@role_required(allowed_roles=("admin",))
def admin_all_appointments(request):
    """Admin views all appointments"""
    appointments = Appointment.objects.all().order_by("-appointment_date")
    
    # Filter by status
    status_filter = request.GET.get("status", "")
    if status_filter:
        appointments = appointments.filter(status=status_filter)
    
    # Filter by patient
    patient_filter = request.GET.get("patient", "")
    if patient_filter:
        appointments = appointments.filter(patient__name__icontains=patient_filter)
    
    # Filter by doctor
    doctor_filter = request.GET.get("doctor", "")
    if doctor_filter:
        appointments = appointments.filter(doctor__user__get_full_name__icontains=doctor_filter)
    
    paginator = Paginator(appointments, 15)
    page = request.GET.get("page")
    appointments_page = paginator.get_page(page)
    
    stats = {
        "total": Appointment.objects.count(),
        "pending": Appointment.objects.filter(status="pending").count(),
        "approved": Appointment.objects.filter(status="approved").count(),
        "completed": Appointment.objects.filter(status="completed").count(),
        "cancelled": Appointment.objects.filter(status="cancelled").count(),
    }
    
    return render(request, "patients/admin_appointments.html", {
        "appointments": appointments_page,
        "status_filter": status_filter,
        "patient_filter": patient_filter,
        "doctor_filter": doctor_filter,
        "stats": stats
    })


