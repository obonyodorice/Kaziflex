from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from jobs.models import Application
from workforce.models import Rating

from .decorators import employer_required, role_required, worker_required
from .forms import (
    EmployerProfileForm,
    EmployerRegisterForm,
    PhoneAuthenticationForm,
    WorkerProfileForm,
    WorkerRegisterForm,
)
from .models import User, WorkerProfile


class PhoneLoginView(LoginView):
    template_name = "accounts/form_page.html"
    authentication_form = PhoneAuthenticationForm
    redirect_authenticated_user = True
    extra_context = {"title": "Welcome back", "subtitle": "Log in with your phone number.", "button": "Log in"}


def register(request, role):
    if role not in (User.Role.WORKER, User.Role.EMPLOYER):
        raise Http404
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")
    form_class = EmployerRegisterForm if role == User.Role.EMPLOYER else WorkerRegisterForm
    form = form_class(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save(role)
        login(request, user)
        messages.success(request, f"Welcome to KaziFlex, {user.display_name}!")
        return redirect("accounts:dashboard")
    if role == User.Role.EMPLOYER:
        title, subtitle = "Create your employer account", "Your first job posting is free."
    else:
        title, subtitle = "Create your worker account", "It is free. Find jobs and apply in minutes."
    return render(request, "accounts/form_page.html", {
        "form": form, "role": role, "title": title, "subtitle": subtitle, "button": "Create account"})


def dashboard(request):
    if not request.user.is_authenticated:
        return redirect("accounts:login")
    if request.user.is_platform_admin:
        return redirect("core:admin_dashboard")
    if request.user.is_employer:
        return redirect("jobs:employer_dashboard")
    return redirect("jobs:worker_dashboard")


@worker_required
def worker_profile(request):
    profile = request.user.worker_profile
    form = WorkerProfileForm(request.POST or None, request.FILES or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Your profile has been saved.")
        return redirect("accounts:worker_profile")
    return render(request, "accounts/form_page.html", {
        "form": form, "title": "My Profile", "button": "Save profile",
        "subtitle": "Employers see this when you apply. Choose your skills so we can show you the right jobs."})


@role_required("employer", "admin")
def worker_detail(request, pk):
    worker = get_object_or_404(WorkerProfile.objects.select_related("user").prefetch_related("skills"), pk=pk)
    reviews = (Rating.objects.filter(application__worker=worker, given_by="employer")
               .select_related("application__job__employer")[:10])
    can_see_phone = request.user.is_platform_admin or Application.objects.filter(
        worker=worker, job__employer=request.user.employer_profile).exists()
    return render(request, "accounts/worker_detail.html", {"worker": worker, "reviews": reviews, "can_see_phone": can_see_phone})


@employer_required
def employer_profile(request):
    profile = request.user.employer_profile
    form = EmployerProfileForm(request.POST or None, request.FILES or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Your business profile has been saved.")
        return redirect("accounts:employer_profile")
    return render(request, "accounts/form_page.html", {
        "form": form, "title": "Business Profile", "button": "Save business profile",
        "subtitle": "Workers see this on your job posts. A complete profile builds trust."})

@login_required
def notification_list(request):
    notifications = request.user.notifications.all()[:50]
    return render(request, "accounts/notifications.html", {"notifications": notifications})


@login_required
@require_POST
def notification_open(request, pk):
    notification = get_object_or_404(request.user.notifications, pk=pk)
    notification.is_read = True
    notification.save(update_fields=["is_read"])
    return redirect(notification.link or "accounts:notifications")


@login_required
@require_POST
def notifications_read_all(request):
    request.user.notifications.filter(is_read=False).update(is_read=True)
    return redirect("accounts:notifications")
