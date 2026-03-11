from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from patients.models import DiseaseRecord
import pandas as pd
from .utils import simple_arima_forecast, calculate_growth_rate, get_seasonal_pattern
import json

@login_required
def predict_view(request):
    """
    ML prediction view using ARIMA - Shows all diseases with trends
    """
    # allow special span option to show last 10 years of history and forecast through 2030
    forecast_days = int(request.GET.get("days", 14))
    span = request.GET.get('span', '')  # e.g. '10y_to_2030'
    
    # Get all unique diseases
    all_diseases = list(DiseaseRecord.objects.values_list("disease_name", flat=True).distinct())
    selected = request.GET.get('disease', 'All')
    disease_forecasts = []
    
    # Determine which diseases to process
    if selected != 'All' and selected in all_diseases:
        diseases_to_iterate = [selected]
    else:
        diseases_to_iterate = all_diseases
    
    for disease_name in diseases_to_iterate:
        # Get records for this disease
        qs = DiseaseRecord.objects.filter(disease_name=disease_name).order_by("diagnosis_date")
        
        data = []
        for r in qs:
            data.append({
                "date": r.diagnosis_date,
                "disease": r.disease_name,
            })
        
        df = pd.DataFrame(data)
        
        forecast_data = []
        growth_rate = None
        total_cases = qs.count()
        latest_date = None
        history_data = []
        
        if not df.empty and len(df) >= 2:
            df['date'] = pd.to_datetime(df['date'])
            latest_date = df['date'].max()
            
            # Get counts by date and build history list
            counts = df.groupby("date").size().reset_index(name="count")

            # If user requested last 10 years -> forecast to 2030, trim history and compute steps accordingly
            if span == '10y_to_2030':
                # history: last 10 years from latest_date
                history_start = (pd.to_datetime(latest_date) - pd.DateOffset(years=10)).normalize()
                counts = counts[counts['date'] >= history_start]
                # forecast days: days from latest_date to 2030-12-31
                forecast_end = pd.Timestamp('2030-12-31')
                steps = (forecast_end.normalize() - pd.to_datetime(latest_date).normalize()).days
                if steps < 1:
                    steps = 0
            else:
                steps = forecast_days
            history_data = [
                {"date": str(d.date()), "count": int(c)}
                for d, c in zip(counts['date'], counts['count'])
            ]
            
            # ARIMA forecast
            try:
                if steps > 0:
                    forecast, conf, model_fit = simple_arima_forecast(
                        counts['date'].values, 
                        counts['count'].values, 
                        steps=steps,
                        order=(1, 1, 1)
                    )
                else:
                    forecast, conf = {}, pd.DataFrame()
                
                # Prepare forecast data for JSON
                for idx, val in forecast.items():
                    forecast_data.append({
                        "date": str(idx.date()),
                        "predicted": round(float(val), 2),
                        "lower": round(float(conf.loc[idx, conf.columns[0]]), 2),
                        "upper": round(float(conf.loc[idx, conf.columns[1]]), 2),
                    })
                
                # Check for alert threshold
                max_predicted = max([f['predicted'] for f in forecast_data]) if forecast_data else 0
                if max_predicted > 100:
                    from alerts.views import check_threshold_and_alert
                    check_threshold_and_alert(int(max_predicted), disease_name)
            except Exception as e:
                # If forecast fails, just show basic info
                forecast_data = []
                print(f"Forecast error for {disease_name}: {e}")
            
            # Growth rate
            growth_rate = calculate_growth_rate(counts['date'].values, counts['count'].values)
        
        diagnosis_info = {
            "disease_name": disease_name,
            "total_cases": total_cases,
            "latest_date": latest_date.strftime("%Y-%m-%d") if latest_date else "N/A",
            "growth_rate": growth_rate,
            "forecast_data": json.dumps(forecast_data),
            "history_data": json.dumps(history_data),
        }
        disease_forecasts.append(diagnosis_info)
    
    # Sort by total cases descending
    disease_forecasts = sorted(disease_forecasts, key=lambda x: x['total_cases'], reverse=True)
    
    context = {
        "forecast_days": forecast_days,
        "disease_forecasts": disease_forecasts,
        "all_diseases": all_diseases,
        "total_diseases": len(all_diseases),
        "selected_disease": selected,
    }
    
    return render(request, "ml/predict.html", context)
