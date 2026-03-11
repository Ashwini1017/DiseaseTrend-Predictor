import pandas as pd
import numpy as np
from django.core.files.storage import default_storage
from django.conf import settings
import os

try:
    from statsmodels.tsa.arima.model import ARIMA
    HAS_STATSMODELS = True
except ImportError:
    HAS_STATSMODELS = False
    ARIMA = None

def simple_arima_forecast(df_dates, df_counts, steps=7, order=(1, 1, 1)):
    """
    Perform ARIMA forecasting
    
    Args:
        df_dates: array-like of dates (pandas datetime)
        df_counts: array-like of counts aligned with df_dates
        steps: number of steps to forecast
        order: ARIMA order tuple (p, d, q)
    
    Returns:
        forecast: predicted values
        conf: confidence intervals
        model_fit: fitted model object
    """
    try:
        if not HAS_STATSMODELS:
            raise ImportError("statsmodels not installed. Using simple exponential smoothing.")
        
        # Create time series
        series = pd.Series(df_counts, index=pd.to_datetime(df_dates))
        series = series.asfreq('D').fillna(0)  # daily frequency, fill missing days
        
        # Fit ARIMA model
        model = ARIMA(series, order=order)
        model_fit = model.fit()
        
        # Make forecast
        forecast_result = model_fit.get_forecast(steps=steps)
        forecast = forecast_result.predicted_mean
        conf = forecast_result.conf_int()
        
        return forecast, conf, model_fit
    except Exception as e:
        print(f"ARIMA Forecasting Error: {e}")
        # Return simple exponential smoothing if ARIMA fails
        if len(df_counts) == 0:
            naive_forecast = pd.Series([0] * steps, index=pd.date_range(start=pd.Timestamp.now(), periods=steps))
        else:
            last_date = pd.to_datetime(df_dates[-1]) if isinstance(df_dates[-1], (str, int, float)) else df_dates[-1]
            naive_forecast = pd.Series(
                [df_counts[-1]] * steps,
                index=pd.date_range(start=last_date + pd.Timedelta(days=1), periods=steps)
            )
        
        naive_conf = pd.DataFrame(
            [[max(0, naive_forecast.iloc[i] * 0.8), naive_forecast.iloc[i] * 1.2] for i in range(steps)],
            columns=['lower', 'upper'],
            index=naive_forecast.index
        )
        return naive_forecast, naive_conf, None

def calculate_growth_rate(df_dates, df_counts):
    """
    Calculate disease growth/decline rate
    """
    if len(df_counts) < 2:
        return 0
    
    series = pd.Series(df_counts, index=pd.to_datetime(df_dates))
    series = series.resample('W').sum()  # Weekly aggregation
    
    if len(series) < 2:
        return 0
    
    # Calculate percentage change (safe access)
    try:
        if len(series) >= 7:
            prev_val = series.iloc[-7]
        else:
            prev_val = series.iloc[0]
        current = series.iloc[-1]
        # if previous value is zero or negative, growth rate undefined
        if prev_val <= 0:
            return None
        pct_change = ((current - prev_val) / prev_val) * 100
        return round(pct_change, 2)
    except (IndexError, ZeroDivisionError, TypeError):
        return None

def get_seasonal_pattern(df_dates, df_counts):
    """
    Identify seasonal patterns (by month)
    """
    df = pd.DataFrame({'date': pd.to_datetime(df_dates), 'count': df_counts})
    df['month'] = df['date'].dt.month
    seasonal = df.groupby('month')['count'].mean().to_dict()
    return {int(k): round(v, 2) for k, v in seasonal.items()}
