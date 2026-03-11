from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView
from analytics import views as analytics_views

urlpatterns = [
    # Admin
    path("admin/", admin.site.urls),
    
    # Apps
    path("accounts/", include("accounts.urls")),
    path("patients/", include("patients.urls")),
    path("analytics/", include("analytics.urls")),
    path("ml/", include("ml.urls")),
    path("ml-models/", include("ml_models.urls")),
    path("alerts/", include("alerts.urls")),
    path("reports/", include("reports.urls")),
    path("chatbot/", include("chatbot.urls")),
    
    # REST API
    path("api/v1/", include("api.urls")),
    path("api/docs/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/swagger/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger"),
    path("api/docs/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    
    # Home
    path("", analytics_views.dashboard, name="home"),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

