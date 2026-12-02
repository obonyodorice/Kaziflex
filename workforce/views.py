from decimal import Decimal

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from accounts.decorators import employer_required, worker_required
from accounts.notifications import notify
from jobs.models import Application, Job

from .forms import AttendanceForm, PaymentForm, RatingForm
from .models import Attendance, Rating
from .services import application_money


def _hired(request):
    return (Application.objects.filter(job__employer=request.user.employer_profile, status=Application.Status.ACCEPTED)
            .select_related("worker__user", "job__category")
            .prefetch_related("attendance_records", "payments", "ratings"))


@employer_required
def workforce(request, mode="workforce"):
    applications = _hired(request).order_by("-job__job_date", "job_id", "worker__user__first_name")
    status = request.GET.get("status", "")
    if status in Job.Status.values:
        applications = applications.filter(job__status=status)
    rows = [{"application": a, "money": application_money(a),
             "rated": any(r.given_by == "employer" for r in a.ratings.all())} for a in applications]
    zero = Decimal("0")
    totals = {
        "earned": sum((r["money"]["earned"] for r in rows), zero),
        "paid": sum((r["money"]["paid"] for r in rows), zero),
        "balance": sum((r["money"]["balance"] for r in rows), zero),
    }
    return render(request, "workforce/workforce.html", {
        "rows": rows, "totals": totals, "mode": mode, "status": status, "statuses": Job.Status.choices})


@employer_required
def attendance(request):
    jobs = (request.user.employer_profile.jobs.filter(workers_recruited__gt=0)
            .exclude(status__in=[Job.Status.DRAFT, Job.Status.CANCELLED]))
    chosen = request.GET.get("job", "")
    job = jobs.filter(pk=int(chosen) if chosen.isdigit() else 0).first() or jobs.first()
    rows = []
    if job:
        applications = (job.applications.filter(status=Application.Status.ACCEPTED)
                        .select_related("worker__user").prefetch_related("attendance_records"))
        for application in applications:
            rows.append({"application": application, "form": AttendanceForm(application=application),
                         "records": list(application.attendance_records.all())[:7]})
    return render(request, "workforce/attendance.html", {"jobs": jobs, "job": job, "rows": rows})


@employer_required
@require_POST
def mark_attendance(request, application_pk):
    application = get_object_or_404(Application.objects.select_related("job"), pk=application_pk,
                                    job__employer=request.user.employer_profile, status=Application.Status.ACCEPTED)
    form = AttendanceForm(request.POST, application=application)
    if form.is_valid():
        day = form.cleaned_data["date"]
        Attendance.objects.update_or_create(
            application=application, date=day,
            defaults={"present": form.cleaned_data["present"], "hours": form.cleaned_data["hours"]})
        messages.success(request, f"Attendance saved for {application.worker.user.display_name}.")
    else:
        messages.error(request, " ".join(e for errors in form.errors.values() for e in errors))
    return redirect(f"{reverse('workforce:attendance')}?job={application.job_id}")


@employer_required
def record_payment(request, application_pk):
    application = get_object_or_404(
        _hired(request), pk=application_pk)
    money = application_money(application)
    form = PaymentForm(request.POST or None, balance=money["balance"])
    if request.method == "POST" and form.is_valid():
        payment = form.save(commit=False)
        payment.application = application
        payment.save()
        notify(application.worker.user, "Payment recorded",
               f"{application.job.employer.business_name} recorded a payment of KES {payment.amount:,.0f} for '{application.job.title}'.",
               reverse("jobs:completed"))
        messages.success(request, "Payment recorded.")
        return redirect("workforce:payments")
    return render(request, "accounts/form_page.html", {
        "form": form, "title": f"Record a payment for {application.worker.user.display_name}", "button": "Save payment",
        "subtitle": (f"{application.job.title}. Earned KES {money['earned']:,.0f}, paid KES {money['paid']:,.0f}, "
                     f"balance owed KES {money['balance']:,.0f}. You record the payment here after you have paid the worker.")})


def _save_rating(request, application, given_by, redirect_name):
    if application.job.status != Job.Status.COMPLETED:
        messages.error(request, "You can rate once the job is completed.")
        return redirect(redirect_name)
    if application.ratings.filter(given_by=given_by).exists():
        messages.error(request, "You have already rated this job.")
        return redirect(redirect_name)
    form = RatingForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        rating = form.save(commit=False)
        rating.application, rating.given_by = application, given_by
        rating.save()
        messages.success(request, "Thank you for your rating.")
        return redirect(redirect_name)
    if given_by == Rating.GivenBy.EMPLOYER:
        title = f"Rate {application.worker.user.display_name}"
    else:
        title = f"Rate {application.job.employer.business_name}"
    return render(request, "accounts/form_page.html", {
        "form": form, "title": title, "button": "Submit rating",
        "subtitle": f"For the job: {application.job.title}. Your honest rating helps other people decide."})


@employer_required
def rate_worker(request, application_pk):
    application = get_object_or_404(_hired(request), pk=application_pk)
    return _save_rating(request, application, Rating.GivenBy.EMPLOYER, "workforce:workforce")


@worker_required
def rate_employer(request, application_pk):
    application = get_object_or_404(
        Application.objects.select_related("job__employer", "worker__user"), pk=application_pk,
        worker=request.user.worker_profile, status=Application.Status.ACCEPTED)
    return _save_rating(request, application, Rating.GivenBy.WORKER, "jobs:completed")