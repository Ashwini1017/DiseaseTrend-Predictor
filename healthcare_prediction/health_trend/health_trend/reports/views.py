from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_http_methods
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, PageBreak, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
import openpyxl
from openpyxl.styles import Font, PatternFill
from io import BytesIO
import csv
from datetime import datetime, timedelta
from django.utils import timezone
from django.db.models import Count
from patients.models import Patient, DiseaseRecord
from ml_models.models import RiskScore, AnomalyDetection
from alerts.models import Notification
from reports.models import ReportTemplate, GeneratedReport
from accounts.decorators import role_required
import json

@login_required
@role_required(['admin', 'doctor', 'analyst'])
def report_builder_view(request):
    """Interface to build custom reports"""
    templates = ReportTemplate.objects.all()
    report_types = ReportTemplate._meta.get_field('report_type').choices
    
    context = {
        'templates': templates,
        'report_types': report_types,
    }
    return render(request, 'reports/report_builder.html', context)


@login_required
@require_http_methods(["POST"])
def generate_report(request):
    """Generate PDF or Excel report"""
    report_type = request.POST.get('report_type')
    format_type = request.POST.get('format', 'PDF')  # PDF or EXCEL
    
    try:
        if format_type == 'PDF':
            response = generate_pdf_report(report_type, request.user)
        else:  # EXCEL
            response = generate_excel_report(report_type, request.user)
        
        # Track generated report
        report_template = ReportTemplate.objects.filter(report_type=report_type).first()
        if report_template:
            GeneratedReport.objects.create(
                template=report_template,
                generated_by=request.user,
                format=format_type,
                status='READY',
                expires_at=timezone.now() + timedelta(days=7)
            )
        
        return response
    
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


def generate_pdf_report(report_type, user):
    """Generate PDF report"""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()
    
    # Title
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=16,
        textColor='#1f4788',
    )
    elements.append(Paragraph("Disease Surveillance Report", title_style))
    elements.append(Spacer(1, 0.3*inch))
    
    if report_type == 'PATIENT_SUMMARY':
        elements.extend(generate_patient_summary_pdf(user))
    elif report_type == 'EPIDEMIC_REPORT':
        elements.extend(generate_epidemic_pdf())
    elif report_type == 'RESOURCE_FORECAST':
        elements.extend(generate_resource_forecast_pdf())
    elif report_type == 'DEMOGRAPHIC_ANALYSIS':
        elements.extend(generate_demographic_pdf())
    elif report_type == 'TREND_ANALYSIS':
        elements.extend(generate_trend_analysis_pdf())
    elif report_type == 'ALERT_SUMMARY':
        elements.extend(generate_alert_summary_pdf(user))
    
    # Footer
    elements.append(Spacer(1, 0.5*inch))
    footer_text = f"Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    elements.append(Paragraph(footer_text, styles['Normal']))
    
    doc.build(elements)
    buffer.seek(0)
    
    response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf"'
    return response


def generate_excel_report(report_type, user):
    """Generate Excel report"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Report"
    
    # Header styling
    header_fill = PatternFill(start_color="1F4788", end_color="1F4788", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    
    if report_type == 'PATIENT_SUMMARY':
        patients = Patient.objects.all()
        ws['A1'] = "Patient Summary Report"
        ws['A3'] = "Name"
        ws['B3'] = "Age"
        ws['C3'] = "Location"
        ws['D3'] = "Risk Level"
        ws['E3'] = "Disease Count"
        
        for idx, patient in enumerate(patients, start=4):
            try:
                risk_level = patient.risk_score.risk_level
            except:
                risk_level = "N/A"
            
            ws[f'A{idx}'] = patient.name
            ws[f'B{idx}'] = patient.age
            ws[f'C{idx}'] = patient.location
            ws[f'D{idx}'] = risk_level
            ws[f'E{idx}'] = patient.diseaserecord_set.count()
    
    elif report_type == 'EPIDEMIC_REPORT':
        diseases = DiseaseRecord.objects.values('disease_name').annotate(count=Count('id')).order_by('-count')
        ws['A1'] = "Epidemic Analysis Report"
        ws['A3'] = "Disease"
        ws['B3'] = "Total Cases"
        ws['C3'] = "Unique Patients"
        
        for idx, disease in enumerate(diseases, start=4):
            ws[f'A{idx}'] = disease['disease_name']
            ws[f'B{idx}'] = disease['count']
            # Calculate unique patients
            unique = DiseaseRecord.objects.filter(disease_name=disease['disease_name']).values('patient').distinct().count()
            ws[f'C{idx}'] = unique
    
    # Apply header styling
    for col in ws.iter_cols(min_row=3, max_row=3):
        for cell in col:
            cell.fill = header_fill
            cell.font = header_font
    
    # Adjust column widths
    for column in ws.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(cell.value)
            except:
                pass
        ws.column_dimensions[column_letter].width = min(max_length + 2, 50)
    
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    
    response = HttpResponse(
        buffer.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx"'
    return response


def generate_patient_summary_pdf(user):
    """Generate patient summary section for PDF"""
    elements = []
    styles = getSampleStyleSheet()
    
    patients = Patient.objects.all()[:50]
    
    data = [['Name', 'Age', 'Location', 'Risk Level', 'Diseases']]
    for patient in patients:
        try:
            risk = patient.risk_score.risk_level
        except:
            risk = "N/A"
        data.append([
            patient.name,
            str(patient.age),
            patient.location or 'N/A',
            risk,
            str(patient.diseaserecord_set.count())
        ])
    
    table = Table(data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), '#1F4788'),
        ('TEXTCOLOR', (0, 0), (-1, 0), '#FFFFFF'),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('GRID', (0, 0), (-1, -1), 1, '#000000'),
    ]))
    
    elements.append(table)
    return elements


def generate_epidemic_pdf():
    """Generate epidemic analysis section for PDF"""
    elements = []
    styles = getSampleStyleSheet()
    
    diseases = DiseaseRecord.objects.values('disease_name').annotate(count=Count('id')).order_by('-count')[:10]
    
    data = [['Disease', 'Total Cases', 'Unique Patients']]
    for disease in diseases:
        unique = DiseaseRecord.objects.filter(disease_name=disease['disease_name']).values('patient').distinct().count()
        data.append([
            disease['disease_name'],
            str(disease['count']),
            str(unique)
        ])
    
    table = Table(data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), '#1F4788'),
        ('TEXTCOLOR', (0, 0), (-1, 0), '#FFFFFF'),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 1, '#000000'),
    ]))
    
    return [table]


def generate_resource_forecast_pdf():
    return [Paragraph("Resource Forecast Report", getSampleStyleSheet()['Heading2'])]


def generate_demographic_pdf():
    return [Paragraph("Demographic Analysis Report", getSampleStyleSheet()['Heading2'])]


def generate_trend_analysis_pdf():
    return [Paragraph("Disease Trend Analysis Report", getSampleStyleSheet()['Heading2'])]


def generate_alert_summary_pdf(user):
    return [Paragraph("Alert Summary Report", getSampleStyleSheet()['Heading2'])]


@login_required
def my_reports_view(request):
    """View generated reports"""
    reports = GeneratedReport.objects.filter(generated_by=request.user).order_by('-generated_at')
    
    context = {
        'reports': reports,
    }
    return render(request, 'reports/my_reports.html', context)
