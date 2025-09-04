from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.views.decorators.csrf import csrf_protect
from django.http import HttpResponseForbidden
from .forms import UserProfileForm, ContactForm, CustomUserCreationForm, CustomUserChangeForm
from .models import UserProfile, ContactMessage
from django.contrib.auth.models import User

def home(request):
    return render(request, 'forms_app/home.html')

def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            username = form.cleaned_data.get('username')
            raw_password = form.cleaned_data.get('password1')
            user = authenticate(username=username, password=raw_password)
            login(request, user)
            messages.success(request, 'Registration successful!')
            return redirect('profile')
    else:
        form = CustomUserCreationForm()
    return render(request, 'forms_app/register.html', {'form': form})

@login_required
def profile(request):
    try:
        profile = request.user.userprofile
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(user=request.user)

    if request.method == 'POST':
        user_form = CustomUserChangeForm(request.POST, instance=request.user)
        profile_form = UserProfileForm(request.POST, request.FILES, instance=profile)

        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Your profile has been updated!')
            return redirect('profile')
    else:
        user_form = CustomUserChangeForm(instance=request.user)
        profile_form = UserProfileForm(instance=profile)

    return render(request, 'forms_app/profile.html', {
        'user_form': user_form,
        'profile_form': profile_form
    })

@csrf_protect
def contact(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            contact_message = form.save(commit=False)

            if not request.user.is_authenticated:
                contact_message.save()
                messages.success(request, 'Your message has been sent!')
            else:
                contact_message.save()

                try:
                    send_mail(
                        f'Contact Form: {contact_message.subject}',
                        f'From: {contact_message.name}\nEmail: {contact_message.email}\n\n{contact_message.message}',
                        settings.DEFAULT_FROM_EMAIL,
                        [settings.ADMIN_EMAIL],
                        fail_silently=False,
                    )
                except Exception as e:
                    print(f"Error sending email: {e}")

                messages.success(request, 'Your message has been sent and we\'ll get back to you soon!')

            return redirect('contact')
    else:
        form = ContactForm()

    return render(request, 'forms_app/contact.html', {'form': form})

@login_required
def admin_dashboard(request):
    if not request.user.is_staff:
        return HttpResponseForbidden("You don't have permission to access this page.")

    messages = ContactMessage.objects.filter(is_read=False)
    return render(request, 'forms_app/admin_dashboard.html', {'messages': messages})

@login_required
def mark_message_read(request, pk):
    if not request.user.is_staff:
        return HttpResponseForbidden("You don't have permission to perform this action.")

    try:
        message = ContactMessage.objects.get(pk=pk)
        message.is_read = True
        message.save()
        messages.success(request, 'Message marked as read.')
    except ContactMessage.DoesNotExist:
        messages.error(request, 'Message not found.')

    return redirect('admin_dashboard')
