#!/usr/bin/env python
"""
Script to fix migration issue and create sample data.
"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'disease_trend.settings')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
django.setup()

from django.db import connection

def fix_appointments():
    print("Fixing existing appointments...")
    
    # First, update appointments to set hospital to NULL since we can't convert string to FK
    with connection.cursor() as cursor:
        # Get all appointments with non-null hospital values
        cursor.execute("SELECT id, hospital FROM patients_appointment WHERE hospital IS NOT NULL AND hospital != ''")
        appointments = cursor.fetchall()
        
        print(f"Found {len(appointments)} appointments with hospital data")
        
        # Update to NULL
        cursor.execute("UPDATE patients_appointment SET hospital = NULL WHERE hospital IS NOT NULL")
        print("Set hospital to NULL for existing appointments")
    
    print("\nNow running migrations...")

def main():
    fix_appointments()
    
    from django.core.management import call_command
    call_command('migrate')
    
    print("\n" + "=" * 50)
    print("Creating Sample Users and Hospitals")
    print("=" * 50)
    
    from django.contrib.auth.models import User
    from accounts.models import Profile
    from patients.models import Hospital

    # Create Hospitals
    hospitals_data = [
        {"name": "City General Hospital", "address": "123 Main Street, Downtown", "phone": "+1-555-0101", "location": "New York"},
        {"name": "St. Mary's Medical Center", "address": "456 Oak Avenue, Uptown", "phone": "+1-555-0102", "location": "Boston"},
        {"name": "Metro Health Clinic", "address": "789 Pine Road, Suburbs", "phone": "+1-555-0103", "location": "Chicago"},
        {"name": "Children's Hospital", "address": "321 Elm Street, Medical District", "phone": "+1-555-0104", "location": "Philadelphia"},
        {"name": "Emergency Care Center", "address": "654 Cedar Lane, West Side", "phone": "+1-555-0105", "location": "San Francisco"},
    ]
    
    print("\n--- Creating Hospitals ---")
    for hospital_data in hospitals_data:
        hospital, created = Hospital.objects.get_or_create(
            name=hospital_data["name"],
            defaults=hospital_data
        )
        if created:
            print(f"  ✓ Created hospital: {hospital.name}")
        else:
            print(f"  - Hospital already exists: {hospital.name}")
    
    # Get first hospital for doctor assignment
    hospital = Hospital.objects.first()
    
    # Create Admin User
    print("\n--- Creating Admin User ---")
    admin_user, created = User.objects.get_or_create(
        username='admin',
        defaults={
            'email': 'admin@example.com',
            'is_staff': True,
            'is_superuser': True
        }
    )
    if created:
        admin_user.set_password('admin123')
        admin_user.save()
        Profile.objects.get_or_create(user=admin_user, defaults={'role': 'admin'})
        print("  ✓ Created admin user (admin / admin123)")
    else:
        admin_user.set_password('admin123')
        admin_user.save()
        print("  - Admin user already exists (admin / admin123)")
    
    # Create Doctor User
    print("\n--- Creating Doctor User ---")
    doctor_user, created = User.objects.get_or_create(
        username='doctor',
        defaults={
            'email': 'doctor@example.com',
            'first_name': 'John',
            'last_name': 'Smith'
        }
    )
    if created:
        doctor_user.set_password('doctor123')
        doctor_user.save()
        print("  ✓ Created doctor user (doctor / doctor123)")
    else:
        doctor_user.set_password('doctor123')
        doctor_user.save()
        print("  - Doctor user already exists (doctor / doctor123)")
    
    doctor_profile, created = Profile.objects.get_or_create(
        user=doctor_user,
        defaults={
            'role': 'doctor',
            'specialization': 'General Physician',
            'hospital': hospital
        }
    )
    if created:
        print(f"  ✓ Created doctor profile with specialization: General Physician")
    else:
        doctor_profile.specialization = 'General Physician'
        doctor_profile.hospital = hospital
        doctor_profile.save()
        print(f"  - Updated doctor profile")
    
    # Create Patient User
    print("\n--- Creating Patient User ---")
    patient_user, created = User.objects.get_or_create(
        username='patient',
        defaults={
            'email': 'patient@example.com',
            'first_name': 'Jane',
            'last_name': 'Doe'
        }
    )
    if created:
        patient_user.set_password('patient123')
        patient_user.save()
        Profile.objects.get_or_create(user=patient_user, defaults={'role': 'patient'})
        print("  ✓ Created patient user (patient / patient123)")
    else:
        patient_user.set_password('patient123')
        patient_user.save()
        print("  - Patient user already exists (patient / patient123)")
    
    # Create additional doctor users with specializations
    print("\n--- Creating Additional Doctors ---")
    specializations = [
        ("dr_cardio", "Cardiology", "Robert", "Brown"),
        ("dr_diabetes", "Diabetes Specialist", "Sarah", "Johnson"),
        ("dr_dental", "Dental Specialist", "Michael", "Wilson"),
    ]
    
    for username, spec, first, last in specializations:
        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                'email': f'{username}@example.com',
                'first_name': first,
                'last_name': last
            }
        )
        if created:
            user.set_password('doctor123')
            user.save()
            print(f"  ✓ Created doctor: {username} ({spec})")
        
        profile, created = Profile.objects.get_or_create(
            user=user,
            defaults={
                'role': 'doctor',
                'specialization': spec,
                'hospital': hospital
            }
        )
        if not created:
            profile.specialization = spec
            profile.hospital = hospital
            profile.save()
    
    print("\n" + "=" * 50)
    print("Setup Complete!")
    print("=" * 50)
    print("\nLogin Credentials:")
    print("  Admin:   admin / admin123")
    print("  Doctor:  doctor / doctor123")
    print("  Patient: patient / patient123")
    print("\nAdditional Doctors:")
    print("  dr_cardio / doctor123 (Cardiology)")
    print("  dr_diabetes / doctor123 (Diabetes Specialist)")
    print("  dr_dental / doctor123 (Dental Specialist)")
    print("=" * 50)

if __name__ == "__main__":
    main()

