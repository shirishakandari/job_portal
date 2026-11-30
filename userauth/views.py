from django.shortcuts import render, redirect
from django.core.mail import send_mail
from django.contrib import messages
import random

def login_with_otp(request):
    return render(request, 'userauth/login.html')

def otp_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.session.get('otp_verified'):
            return redirect('login')
        return view_func(request, *args, **kwargs)

    return wrapper
def send_otp(request):
    if request.method == 'POST':
        email = request.POST.get('email')

        otp = str(random.randint(100000, 999999))
        request.session['otp'] = otp
        request.session['email'] = email

        messages.success(request, f"Your test OTP is: {otp}")

        return redirect('login')

    return redirect('login')
def verify_otp(request):
    if request.method == 'POST':
        entered_otp = request.POST.get('otp')
        saved_otp = request.session.get('otp')

        if entered_otp == saved_otp:
            request.session['otp_verified'] = True
            messages.success(request, "Login successful!")
            return redirect('home')
        else:
            messages.error(request, "Invalid OTP. Please try again.")

    return redirect('login')