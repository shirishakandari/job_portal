from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.login_with_otp, name='login'),
    path('send-otp/', views.send_otp, name='send_otp'),
    path('verify-otp/', views.verify_otp, name='verify_otp'),
]