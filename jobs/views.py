from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Case, IntegerField, Q, Value, When
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import worker_required
from workforce.services import application_money

from . import services
from .forms import ApplyForm, ComplaintForm, JobFilterForm
from .models import Application, Job


def job_list(request):
    form = JobFilterForm(request.GET)
    jobs = Job.objects.visible().select_related("category", "employer__user")
    if form.is_valid():
        data = form.cleaned_data
        if data["q"]:
            jobs = jobs.filter(Q(title__icontains=data["q"]) | Q(description__icontains=data["q"]))
        if data["location"]:
            jobs = jobs.filter(location__icontains=data["location"])
        if data["category"]:
            jobs = jobs.filter(category=data["category"])
        if data["min_pay"] is not None:
            jobs = jobs.filter(pay_amount__gte=data["min_pay"])
        if data["pay_basis"]:
            jobs = jobs.filter(pay_basis=data["pay_basis"])
        if data["date"]:
            jobs = jobs.filter(job_date=data["date"])

    jobs = jobs.annotate(
        is_full=Case(When(status=Job.Status.FULL, then=Value(1)), default=Value(0), output_field=IntegerField())
    ).order_by("is_full", "job_date", "-created_at")

    page = Paginator(jobs, 9).get_page(request.GET.get("page"))

    # Tell each card whether this worker has already applied.
    if request.user.is_authenticated and request.user.is_worker:
        mine = dict(Application.objects.filter(worker=request.user.worker_profile, job__in=list(page))
                    .values_list("job_id", "status"))
        for job in page:
            job.my_status = mine.get(job.pk)

    query = request.GET.copy()
    query.pop("page", None)
    return render(request, "jobs/job_list.html", {"form": form, "page": page, "querystring": query.urlencode()})


def job_detail(request, pk):
    job = get_object_or_404(Job.objects.select_related("category", "employer__user"), pk=pk)
    user = request.user
    is_owner = user.is_authenticated and user.is_employer and job.employer.user_id == user.id
    my_application = None
    if user.is_authenticated and user.is_worker:
        my_application = Application.objects.filter(job=job, worker=user.worker_profile).first()
    is_admin = user.is_authenticated and user.is_platform_admin

    if not (Job.objects.visible().filter(pk=job.pk).exists() or is_owner or my_application or is_admin):
        raise Http404

    similar = (Job.objects.visible().filter(category=job.category).exclude(pk=job.pk)
               .exclude(status=Job.Status.FULL).select_related("category")[:3])
    return render(request, "jobs/job_detail.html", {
        "job": job, "is_owner": is_owner, "my_application": my_application, "similar_jobs": similar,
        "can_apply": user.is_authenticated and user.is_worker and my_application is None and job.is_open_for_applications,
        "apply_form": ApplyForm(),
    })

@worker_required
@require_POST
def apply_job(request, pk):
    job = get_object_or_404(Job, pk=pk)
    form = ApplyForm(request.POST)
    note = form.cleaned_data["note"] if form.is_valid() else ""
    try:
        services.apply_to_job(job, request.user.worker_profile, note)
        messages.success(request, "Application sent! The employer will reply through your notifications.")
    except ValidationError as error:
        messages.error(request, error.messages[0])
    return redirect("jobs:detail", pk=pk)


@worker_required
@require_POST
def withdraw_application(request, pk):
    application = get_object_or_404(Application, pk=pk, worker=request.user.worker_profile)
    try:
        services.withdraw_application(application)
        messages.success(request, "Your application has been withdrawn.")
    except ValidationError as error:
        messages.error(request, error.messages[0])
    return redirect("jobs:my_applications")

@worker_required
def worker_dashboard(request):
    worker = request.user.worker_profile
    applications = worker.applications.select_related("job__category", "job__employer")
    accepted = applications.filter(status=Application.Status.ACCEPTED)

    open_jobs = (Job.objects.visible().exclude(status=Job.Status.FULL).exclude(applications__worker=worker)
                 .select_related("category", "employer"))
    matching = open_jobs.filter(category__in=worker.skills.all())
    recommended = (matching if matching.exists() else open_jobs).order_by("job_date")[:6]

    return render(request, "jobs/worker/dashboard.html", {
        "worker": worker,
        "recommended_jobs": recommended,
        "pending_count": applications.filter(status__in=["applied", "shortlisted"]).count(),
        "application_count": applications.exclude(status="withdrawn").count(),
        "active_assignments": accepted.filter(job__status__in=Job.ACTIVE_STATUSES)[:5],
        "completed_count": accepted.filter(job__status=Job.Status.COMPLETED).count(),
        "recent_applications": applications[:5],
        "notifications": request.user.notifications.all()[:5],
        "needs_skills": not worker.skills.exists(),
    })


@worker_required
def my_jobs_page(request, tab=None):

    tab = tab or request.GET.get("tab", "all")
    mine = (request.user.worker_profile.applications
            .select_related("job__category", "job__employer")
            .prefetch_related("attendance_records", "payments", "ratings"))
    accepted = mine.filter(status=Application.Status.ACCEPTED)
    tabs = {
        "all": mine,
        "pending": mine.filter(status__in=[Application.Status.APPLIED, Application.Status.SHORTLISTED]),
        "active": accepted.filter(job__status__in=Job.ACTIVE_STATUSES),
        "completed": accepted.filter(job__status=Job.Status.COMPLETED),
    }
    if tab not in tabs:
        tab = "all"
    rows = []
    for application in tabs[tab]:
        accepted_here = application.status == Application.Status.ACCEPTED
        rows.append({
            "application": application,
            "money": application_money(application) if accepted_here else None,
            "rated_employer": any(r.given_by == "worker" for r in application.ratings.all()),
        })
    return render(request, "jobs/worker/my_jobs.html", {
        "rows": rows, "tab": tab,
        "tab_list": [(key, label, tabs[key].count()) for key, label in
                     [("all", "All"), ("pending", "Pending"), ("active", "Active"), ("completed", "Completed")]]})


@login_required
def submit_complaint(request):
    if request.user.is_platform_admin:
        return redirect("core:admin_complaints")
    form = ComplaintForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        complaint = form.save(commit=False)
        complaint.filed_by = request.user
        complaint.save()
        messages.success(request, "Thank you. An administrator will look into this.")
        return redirect("accounts:dashboard")
    return render(request, "accounts/form_page.html", {
        "form": form, "title": "Report a problem", "button": "Send to KaziFlex",
        "subtitle": "Tell us what went wrong. A KaziFlex administrator will look into it and reply in your notifications."})
