# Appointment Management Feature - Implementation Guide

## Overview
A complete **Patient Appointment Management System** has been successfully integrated into the health_trend project. This feature enables patients to book appointments, doctors to manage their schedules, and admins to oversee all appointments in the system.

---

## Database Model

### Appointment Model
**Location:** `patients/models.py`

```python
class Appointment(models.Model):
    patient = ForeignKey(Patient)
    doctor = ForeignKey(Profile, limit_choices_to={"role": "doctor"})
    hospital = CharField(max_length=200)
    appointment_date = DateField()
    appointment_time = TimeField()
    status = CharField(choices=[
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ])
    reason = TextField(blank=True)
    notes = TextField(blank=True)
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)
```

**Key Features:**
- Patient-Doctor relationship through ForeignKeys
- Status tracking with 4 states
- Optional reason and doctor notes fields
- Unique constraint to prevent duplicate appointments
- Automatic timestamp tracking

---

## Features & Endpoints

### 1. PATIENT FEATURES

#### A. Book Appointment
- **URL:** `/patients/appointments/book/`
- **View:** `book_appointment()`
- **Form:** `AppointmentForm`
- **Template:** `book_appointment.html`
- **Permissions:** Patient only
- **Features:**
  - Select doctor
  - Choose hospital/clinic
  - Set date and time
  - Add reason for visit
  - Automatic status set to "pending"
  - Success notification

#### B. View My Appointments
- **URL:** `/patients/appointments/my/`
- **View:** `view_my_appointments()`
- **Template:** `my_appointments.html`
- **Permissions:** Patient only
- **Features:**
  - List all appointments in order
  - View appointment details
  - Status badges (Pending, Approved, Completed, Cancelled)
  - Action buttons for pending/approved appointments
  - Pagination support

#### C. Cancel Appointment
- **URL:** `/patients/appointments/<id>/cancel/`
- **View:** `cancel_appointment()`
- **Template:** `cancel_appointment.html`
- **Permissions:** Patient only (own appointments only)
- **Features:**
  - Confirmation page with appointment details
  - Prevent cancellation of completed/already cancelled appointments
  - Status changed to "cancelled"
  - Redirect to appointments list after cancellation

---

### 2. DOCTOR FEATURES

#### A. View Daily Schedule
- **URL:** `/patients/appointments/doctor/`
- **View:** `doctor_appointments()`
- **Template:** `doctor_appointments.html`
- **Permissions:** Doctor only
- **Features:**
  - Filter by status (Pending, Approved, Completed, Cancelled)
  - Filter by date
  - Paginated list (10 per page)
  - Display patient information
  - Quick action buttons based on appointment status
  - Patient phone and medical details preview

#### B. Approve Appointment
- **URL:** `/patients/appointments/<id>/approve/`
- **View:** `approve_appointment()`
- **Form:** `AppointmentApprovalForm`
- **Template:** `approve_appointment.html`
- **Permissions:** Doctor only (assigned appointments only)
- **Features:**
  - View complete patient profile
  - Set appointment status
  - Add notes/instructions
  - Patient allergy and blood type display
  - Confirmation form

#### C. Mark Appointment Completed
- **URL:** `/patients/appointments/<id>/complete/`
- **View:** `complete_appointment()`
- **Form:** `AppointmentApprovalForm`
- **Template:** `complete_appointment.html`
- **Permissions:** Doctor only (assigned appointments only)
- **Features:**
  - Add medical notes/observations
  - Automatic status change to "completed"
  - Document visit findings and recommendations

---

### 3. ADMIN FEATURES

#### A. View All Appointments
- **URL:** `/patients/appointments/admin/all/`
- **View:** `admin_all_appointments()`
- **Template:** `admin_appointments.html`
- **Permissions:** Admin only
- **Features:**
  - View all appointments system-wide
  - Advanced filtering:
    - Filter by status
    - Search by patient name
    - Search by doctor name
  - Statistics dashboard showing:
    - Total appointments
    - Pending count
    - Approved count
    - Completed count
    - Cancelled count
  - Paginated list (15 per page)
  - Detailed appointment information
  - Timestamp tracking

---

## URLs Configuration

All appointment URLs are registered in `patients/urls.py`:

```
Patient URLs:
  /patients/appointments/book/                    - Book new appointment
  /patients/appointments/my/                      - View my appointments
  /patients/appointments/<id>/cancel/             - Cancel appointment

Doctor URLs:
  /patients/appointments/doctor/                  - View daily schedule
  /patients/appointments/<id>/approve/            - Approve appointment
  /patients/appointments/<id>/complete/           - Mark as completed

Admin URLs:
  /patients/appointments/admin/all/               - View all appointments
```

---

## Forms

### AppointmentForm
**Location:** `patients/forms.py`

Fields:
- `doctor` - Select doctor (dropdown)
- `hospital` - Hospital/clinic name
- `appointment_date` - Date picker
- `appointment_time` - Time picker
- `reason` - Textarea for appointment reason

### AppointmentApprovalForm
**Location:** `patients/forms.py`

Fields:
- `status` - Status selector (for doctors to approve)
- `notes` - Doctor's notes textarea

---

## Templates Created

1. **`book_appointment.html`** - Patient appointment booking form
2. **`my_appointments.html`** - Patient appointment list
3. **`cancel_appointment.html`** - Appointment cancellation confirmation
4. **`doctor_appointments.html`** - Doctor's daily schedule
5. **`approve_appointment.html`** - Appointment approval form
6. **`complete_appointment.html`** - Appointment completion form
7. **`admin_appointments.html`** - Admin appointment management dashboard

All templates include:
- Bootstrap 5 styling
- Responsive design
- Status badges
- Action buttons
- Pagination
- Filter controls
- Error messages
- Success notifications

---

## Django Admin Integration

**Location:** `patients/admin.py`

The Appointment model is registered in Django admin with:
- List display: ID, Patient, Doctor, Date, Time, Status, Creation date
- Filters: Status, Appointment date, Hospital
- Search: Patient name, Doctor username, Hospital
- Readonly fields: Creation and update timestamps
- Custom fieldsets for organized display

---

## Database Migration

- **Migration file:** `patients/migrations/0004_appointment.py`
- **Status:** Applied successfully ✓
- **Changes:** Created `patients_appointment` table

---

## Permission & Authorization

Role-based access control using `@role_required` decorator:

| Feature | Patient | Doctor | Admin |
|---------|---------|--------|-------|
| Book appointment | ✓ | ✗ | ✗ |
| View own appointments | ✓ | ✗ | ✗ |
| Cancel own appointment | ✓ | ✗ | ✗ |
| View daily schedule | ✗ | ✓ | ✗ |
| Approve appointment | ✗ | ✓ | ✗ |
| Mark completed | ✗ | ✓ | ✗ |
| View all appointments | ✗ | ✗ | ✓ |

---

## Workflow Diagram

```
PATIENT WORKFLOW:
1. Patient logs in → /patients/my-profile/
2. Clicks "Book Appointment" → /patients/appointments/book/
3. Fills form (doctor, date, time, reason)
4. Submits → Appointment created with status="pending"
5. Views /patients/appointments/my/ to check status
6. Can cancel if needed → status="cancelled"

DOCTOR WORKFLOW:
1. Doctor logs in → /patients/appointments/doctor/
2. Sees pending appointments
3. Clicks "Approve" → /patients/appointments/<id>/approve/
4. Reviews patient info & sets status
5. After visit, clicks "Complete" → /patients/appointments/<id>/complete/
6. Adds medical notes → status="completed"

ADMIN WORKFLOW:
1. Admin logs in → /patients/appointments/admin/all/
2. Sees all appointments with statistics
3. Can filter by status, patient, or doctor
4. Monitor appointment metrics
5. View complete audit trail
```

---

## Usage Examples

### For Patients:
1. Navigate to `/patients/appointments/book/`
2. Select a doctor and hospital
3. Choose appointment date and time
4. Add reason for visit
5. Submit to book (status: pending)
6. Check status at `/patients/appointments/my/`
7. Cancel if needed before approval

### For Doctors:
1. Go to `/patients/appointments/doctor/`
2. Filter appointments by status or date
3. Click "Approve" on pending appointments
4. Add notes and save
5. When appointment time arrives, click "Complete"
6. Add medical observations and finalize

### For Admins:
1. Navigate to `/patients/appointments/admin/all/`
2. View statistics dashboard
3. Use filters to search for specific appointments
4. Monitor appointment statuses
5. Track appointment trends

---

## Technical Details

**Models:** 1 new model (Appointment)
**Views:** 8 new view functions
**Templates:** 7 new HTML templates
**Forms:** 2 new form classes
**URL patterns:** 9 new routes
**Migrations:** 1 migration file
**Admin registrations:** 1 new admin class
**Status:** ✓ Fully implemented and tested

---

## Notes

- Appointments are unique per patient-doctor-date-time combination
- Doctors are limited to their assigned profile
- Patients can only manage their own appointments
- Status changes are atomic and logged with timestamps
- All templates include responsive design for mobile devices
- Role-based access is enforced at the view level

---

## Future Enhancements (Optional)

- Email notifications for status changes
- SMS reminders before appointments
- Calendar view for visualization
- Appointment rescheduling
- Rating/feedback system for appointments
- Automated availability checking
- Video consultation support
- Appointment templates for recurring visits

---

**Feature Status:** ✓ COMPLETE & DEPLOYED
**Last Updated:** March 8, 2026
