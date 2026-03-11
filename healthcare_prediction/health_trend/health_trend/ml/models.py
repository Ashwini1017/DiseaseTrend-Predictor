from django.db import models

# ML app models for storing trained models and predictions
class ModelVersion(models.Model):
    name = models.CharField(max_length=100)
    version = models.CharField(max_length=50)
    model_type = models.CharField(max_length=50)  # e.g., ARIMA, Prophet
    created_at = models.DateTimeField(auto_now_add=True)
    accuracy = models.FloatField(default=0.0)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"{self.name} v{self.version}"

class Prediction(models.Model):
    model = models.ForeignKey(ModelVersion, on_delete=models.CASCADE)
    disease_name = models.CharField(max_length=200)
    predicted_date = models.DateField()
    predicted_value = models.IntegerField()
    confidence_lower = models.IntegerField()
    confidence_upper = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.disease_name} - {self.predicted_date}: {self.predicted_value}"
