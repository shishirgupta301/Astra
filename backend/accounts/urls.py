# Account URLs — register, JWT login/refresh, profile
from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from . import views

urlpatterns = [
    path('register/', views.register_view, name='register'),
    path('captcha/', views.captcha_view, name='captcha'),
    path('jwt/create/', views.custom_token_create_view, name='jwt-create'),
    path('jwt/refresh/', TokenRefreshView.as_view(), name='jwt-refresh'),
    path('profile/', views.profile_view, name='profile'),
]
