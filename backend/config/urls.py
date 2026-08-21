from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from accounts import views as account_views

urlpatterns = [
    path('admin/', admin.site.urls),
    # API health probe (unversioned — infrastructure concern)
    path('api/health/', account_views.health_view, name='health'),
    # Auth service (v1)
    path('api/v1/auth/', include('accounts.urls')),
    # API documentation
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='docs'),
]
