from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from patients.models import DiseaseRecord, Patient
from django.db.models import Avg
import pandas as pd
from datetime import datetime, timedelta
import json

def determine_risk_level(df):
    """
    Determine risk level based on trend analysis
    Low: stable or declining
    Medium: moderate increase
    High: significant increase
    """
    if df.empty or len(df) < 2:
        return "Low", 0
    
    series = df.groupby("date").size()
    if len(series) < 7:
        return "Low", 0
    
    recent = series[-7:].mean()
    historical = series[:-7].mean() if len(series) > 7 else series.mean()
    
    if historical == 0:
        return "High" if recent > 0 else "Low", recent
    
    ratio = recent / (historical + 1e-6)
    
    if ratio > 2:
        return "High", ratio
    if ratio > 1.2:
        return "Medium", ratio
    return "Low", ratio

@login_required
def dashboard(request):
    # Redirect patients to their own profile
    if request.user.profile.role == "patient":
        return redirect("patients:my_profile")
    
    # Get all disease records
    qs = DiseaseRecord.objects.all().order_by("diagnosis_date")
    
    # Convert to DataFrame for easy grouping
    data = []
    for r in qs:
        data.append({
            "disease": r.disease_name,
            "date": r.diagnosis_date,
            "location": r.patient.location,
            "age": r.patient.age,
            "gender": r.patient.gender,
            "severity": r.severity,
        })
    
    df = pd.DataFrame(data)
    
    # Initialize default values
    daily = []
    monthly = []
    yearly = []
    disease_counts = {}
    location_counts = {}
    age_group = {}
    severity_dist = {}
    gender_dist = {}
    risk_level = "Low"
    risk_ratio = 0
    total_patients = Patient.objects.count()
    total_records = DiseaseRecord.objects.count()
    
    if not df.empty:
        df['date'] = pd.to_datetime(df['date'])
        
        # Daily trend - convert date to string for JSON serialization
        daily_data = df.groupby(df['date'].dt.date).size().reset_index(name="count")
        daily_data['date'] = daily_data['date'].astype(str)
        daily = daily_data.to_dict(orient="records")
        
        # Monthly trend
        monthly_data = df.groupby(df['date'].dt.to_period("M")).size().reset_index(name="count")
        monthly_data['date'] = monthly_data['date'].astype(str)
        monthly = monthly_data.to_dict(orient="records")
        
        # Yearly trend
        yearly_data = df.groupby(df['date'].dt.year).size().reset_index(name="count")
        yearly = yearly_data.to_dict(orient="records")
        
        # Disease distribution
        disease_counts = df['disease'].value_counts().to_dict()
        
        # Location distribution
        location_counts = df['location'].value_counts().to_dict()
        
        # Age group analysis
        bins = [0, 18, 30, 45, 60, 200]
        labels = ["0-17", "18-29", "30-44", "45-59", "60+"]
        df['age_group'] = pd.cut(df['age'], bins=bins, labels=labels, right=False)
        age_group = df['age_group'].value_counts().to_dict()
        
        # Severity distribution
        severity_dist = df['severity'].value_counts().to_dict()
        
        # Gender distribution
        gender_dist = df['gender'].value_counts().to_dict()
        
        # Risk level determination
        risk_level, risk_ratio = determine_risk_level(df)
    
    context = {
        "daily": json.dumps(daily),
        "monthly": json.dumps(monthly),
        "yearly": json.dumps(yearly),
        "disease_counts": json.dumps(disease_counts),
        "location_counts": json.dumps(location_counts),
        "age_group": json.dumps({str(k): v for k, v in age_group.items()}),
        "severity_dist": json.dumps(severity_dist),
        "gender_dist": json.dumps(gender_dist),
        "risk_level": risk_level,
        "risk_ratio": round(risk_ratio, 2),
        "total_patients": total_patients,
        "total_records": total_records,
    }
    
    return render(request, "analytics/dashboard.html", context)


@login_required
def map_view(request):
    """Show a geographic heatmap of disease cases using Folium"""
    from django.db.models import Count
    import folium

    # aggregate counts by location string
    loc_qs = DiseaseRecord.objects.values('patient__location').annotate(count=Count('id'))

    # dummy coordinates mapping for example locations
    coords = {
        'Demo City': (12.9716, 77.5946),
        'Central Hospital': (12.9716, 77.5946),
        'West Clinic': (12.9352, 77.6245),
    }

    # create map centered roughly at India
    m = folium.Map(location=[20, 0], zoom_start=2)
    for rec in loc_qs:
        loc = rec['patient__location']
        if loc in coords:
            lat, lon = coords[loc]
            folium.CircleMarker(
                location=[lat, lon],
                radius=5 + rec['count'],
                popup=f"{loc}: {rec['count']} cases",
                color='crimson',
                fill=True,
                fill_opacity=0.6,
            ).add_to(m)
    map_html = m._repr_html_()
    return render(request, 'analytics/map.html', {'map_html': map_html})

@login_required
def analytics_view(request):
    """
    Detailed analytics view with filters
    """
    # Get filter parameters
    disease_filter = request.GET.get("disease", "")
    location_filter = request.GET.get("location", "")
    start_date = request.GET.get("start_date", "")
    end_date = request.GET.get("end_date", "")
    
    # Base queryset
    qs = DiseaseRecord.objects.all()
    
    # Apply filters
    if disease_filter:
        qs = qs.filter(disease_name__icontains=disease_filter)
    if location_filter:
        qs = qs.filter(patient__location__icontains=location_filter)
    if start_date:
        try:
            start = pd.to_datetime(start_date).date()
            qs = qs.filter(diagnosis_date__gte=start)
        except:
            pass
    if end_date:
        try:
            end = pd.to_datetime(end_date).date()
            qs = qs.filter(diagnosis_date__lte=end)
        except:
            pass
    
    # Get unique diseases and locations for filter dropdowns
    all_diseases = DiseaseRecord.objects.values_list("disease_name", flat=True).distinct()
    all_locations = Patient.objects.values_list("location", flat=True).distinct()
    
    # Convert to DataFrame
    data = []
    for r in qs.order_by("diagnosis_date"):
        data.append({
            "disease": r.disease_name,
            "date": r.diagnosis_date,
            "location": r.patient.location,
            "age": r.patient.age,
            "gender": r.patient.gender,
            "severity": r.severity,
            "visit_type": r.visit_type,
        })
    
    df = pd.DataFrame(data)
    
    # Calculate statistics
    stats = {
        "total_records": len(qs),
        "unique_diseases": len(all_diseases),
        "unique_locations": len(set(qs.values_list("patient__location", flat=True))),
    }
    
    # Age vs Disease correlation
    if not df.empty:
        df['date'] = pd.to_datetime(df['date'])
        age_disease = df.groupby("disease")['age'].agg(['mean', 'min', 'max']).round(2)
        stats['age_disease'] = age_disease.to_dict(orient='index')
    
    context = {
        "filters": {
            "disease": disease_filter,
            "location": location_filter,
            "start_date": start_date,
            "end_date": end_date,
        },
        "all_diseases": all_diseases,
        "all_locations": all_locations,
        "stats": stats,
        "records_count": len(qs),
    }
    
    return render(request, "analytics/analytics.html", context)


@login_required
def patient_details(request):
    """Detailed view of all patients with statistics"""
    from django.core.paginator import Paginator
    from django.db.models import Count, Q

    # Get all patients with disease record counts
    patients = Patient.objects.annotate(
        disease_count=Count('disease_records'),
        recent_records=Count('disease_records', filter=Q(disease_records__diagnosis_date__gte=datetime.now().date() - timedelta(days=30)))
    ).order_by('-disease_count')

    # Pagination
    paginator = Paginator(patients, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Statistics
    total_patients = patients.count()
    patients_with_records = patients.filter(disease_count__gt=0).count()
    avg_diseases_per_patient = patients.aggregate(avg=Avg('disease_count'))['avg'] or 0
    
    # Calculate active rate percentage
    active_rate = (patients_with_records / total_patients * 100) if total_patients > 0 else 0

    # Age distribution
    age_groups = {
        '0-17': patients.filter(age__lt=18).count(),
        '18-29': patients.filter(age__range=(18, 29)).count(),
        '30-44': patients.filter(age__range=(30, 44)).count(),
        '45-59': patients.filter(age__range=(45, 59)).count(),
        '60+': patients.filter(age__gte=60).count(),
    }
    
    # Convert to lists for JavaScript
    age_labels = list(age_groups.keys())
    age_data = list(age_groups.values())

    # Gender distribution
    gender_dist = {
        'Male': patients.filter(gender='M').count(),
        'Female': patients.filter(gender='F').count(),
        'Other': patients.filter(~Q(gender__in=['M', 'F'])).count(),
    }
    
    # Convert to lists for JavaScript
    gender_labels = list(gender_dist.keys())
    gender_data = list(gender_dist.values())

    context = {
        'page_obj': page_obj,
        'total_patients': total_patients,
        'patients_with_records': patients_with_records,
        'avg_diseases_per_patient': round(avg_diseases_per_patient, 2),
        'active_rate': round(active_rate, 1),
        'age_groups': age_groups,
        'age_labels': json.dumps(age_labels),
        'age_data': json.dumps(age_data),
        'gender_dist': gender_dist,
        'gender_labels': json.dumps(gender_labels),
        'gender_data': json.dumps(gender_data),
    }

    return render(request, 'analytics/patient_details.html', context)


@login_required
def disease_records_view(request):
    """Detailed view of all disease records"""
    from django.core.paginator import Paginator
    from django.db.models import Count

    # Get all disease records with patient info
    records = DiseaseRecord.objects.select_related('patient').order_by('-diagnosis_date')

    # Pagination
    paginator = Paginator(records, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Statistics
    total_records = records.count()

    # Disease frequency
    disease_freq_qs = DiseaseRecord.objects.values('disease_name').annotate(
        count=Count('id')
    ).order_by('-count')[:10]
    
    # Convert to lists for JavaScript
    disease_names = [item['disease_name'] for item in disease_freq_qs]
    disease_counts = [item['count'] for item in disease_freq_qs]

    # Severity distribution
    severity_dist = {
        'Mild': records.filter(severity='Mild').count(),
        'Moderate': records.filter(severity='Moderate').count(),
        'Severe': records.filter(severity='Severe').count(),
        'Critical': records.filter(severity='Critical').count(),
    }
    
    # Convert to lists for JavaScript
    severity_labels = list(severity_dist.keys())
    severity_data = list(severity_dist.values())

    # Monthly trend (last 12 months)
    monthly_trend = []
    monthly_labels = []
    monthly_data = []
    for i in range(11, -1, -1):
        date = datetime.now().date() - timedelta(days=i*30)
        month_start = date.replace(day=1)
        month_end = (month_start + timedelta(days=32)).replace(day=1) - timedelta(days=1)

        count = records.filter(diagnosis_date__range=(month_start, month_end)).count()
        month_label = month_start.strftime('%b %Y')
        monthly_trend.append({
            'month': month_label,
            'count': count
        })
        monthly_labels.append(month_label)
        monthly_data.append(count)

    # Current month count (last item in monthly_trend)
    current_month_count = monthly_trend[-1]['count'] if monthly_trend else 0

    context = {
        'page_obj': page_obj,
        'total_records': total_records,
        'disease_freq': disease_freq_qs,
        'disease_names': json.dumps(disease_names),
        'disease_counts': json.dumps(disease_counts),
        'severity_dist': severity_dist,
        'severity_labels': json.dumps(severity_labels),
        'severity_data': json.dumps(severity_data),
        'monthly_trend': monthly_trend,
        'monthly_labels': json.dumps(monthly_labels),
        'monthly_data': json.dumps(monthly_data),
        'current_month_count': current_month_count,
    }

    return render(request, 'analytics/disease_records.html', context)


@login_required
def risk_analysis_view(request):
    """Detailed risk analysis view"""
    from django.db.models import Count, Avg

    # Get all disease records for analysis
    records = DiseaseRecord.objects.select_related('patient').order_by('diagnosis_date')

    # Convert to DataFrame for analysis
    data = []
    for r in records:
        data.append({
            "disease": r.disease_name,
            "date": r.diagnosis_date,
            "location": r.patient.location,
            "age": r.patient.age,
            "gender": r.patient.gender,
            "severity": r.severity,
        })

    df = pd.DataFrame(data)

    # Risk analysis
    risk_level = "Low"
    risk_ratio = 0
    risk_factors = []
    recommendations = []

    if not df.empty:
        df['date'] = pd.to_datetime(df['date'])

        # Overall risk assessment
        risk_level, risk_ratio = determine_risk_level(df)

        # Risk factors analysis
        if len(df) > 7:
            # Recent vs historical comparison
            recent = df[df['date'] >= (df['date'].max() - pd.Timedelta(days=7))].shape[0]
            historical_avg = df[df['date'] < (df['date'].max() - pd.Timedelta(days=7))].shape[0] / max(1, (df['date'].max() - df['date'].min()).days / 7)

            if recent > historical_avg * 1.5:
                risk_factors.append("Significant increase in recent cases")
                recommendations.append("Increase monitoring and resource allocation")

            # High-risk diseases
            disease_counts = df['disease'].value_counts()
            for disease, count in disease_counts.items():
                if count > len(df) * 0.1:  # More than 10% of cases
                    risk_factors.append(f"High prevalence of {disease}")
                    recommendations.append(f"Focus prevention efforts on {disease}")

            # Age risk factors
            high_risk_ages = df[df['age'] > 60]
            if len(high_risk_ages) > len(df) * 0.3:
                risk_factors.append("High proportion of elderly patients")
                recommendations.append("Prioritize elderly care and vaccination programs")

            # Severity analysis
            severe_cases = df[df['severity'].isin(['Severe', 'Critical'])]
            if len(severe_cases) > len(df) * 0.2:
                risk_factors.append("High proportion of severe cases")
                recommendations.append("Prepare for increased hospital capacity needs")

    # Risk trend over time
    risk_trend = []
    risk_periods = []
    risk_ratios = []
    if not df.empty and len(df) > 14:
        for i in range(0, min(30, len(df)), 7):
            subset = df.iloc[-i-7:-i] if i > 0 else df.iloc[-7:]
            if not subset.empty:
                level, ratio = determine_risk_level(subset)
                period = f"Week {len(risk_trend)+1}"
                risk_trend.append({
                    'period': period,
                    'level': level,
                    'ratio': round(ratio, 2)
                })
                risk_periods.append(period)
                risk_ratios.append(round(ratio, 2))

    context = {
        'risk_level': risk_level,
        'risk_ratio': round(risk_ratio, 2),
        'risk_factors': risk_factors,
        'recommendations': recommendations,
        'risk_trend': risk_trend,
        'risk_periods': json.dumps(risk_periods),
        'risk_ratios': json.dumps(risk_ratios),
        'total_records': len(records),
        'analysis_period': f"{records.first().diagnosis_date if records.exists() else 'N/A'} to {records.last().diagnosis_date if records.exists() else 'N/A'}"
    }

    return render(request, 'analytics/risk_analysis.html', context)
