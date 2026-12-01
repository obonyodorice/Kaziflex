from datetime import timedelta

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import employer_required
from accounts.models import WorkerProfile
from billing.models import PostingFee
from billing.services import quote_posting_fee
from core.http import safe_next
from core.models import Category
from workforce.models import WagePayment

from . import services
from .forms import JobForm
from .models import Application, Job


def _own_job(request, pk, **extra):
    return get_object_or_404(Job, pk=pk, employer=request.user.employer_profile, **extra)


@employer_required
def employer_dashboard(request):
    employer = request.user.employer_profile
    jobs = employer.jobs.all()
    applications = Application.objects.filter(job__employer=employer)

    wages_paid = WagePayment.objects.filter(application__job__employer=employer).aggregate(t=Sum("amount"))["t"] or 0
    fees = PostingFee.objects.filter(employer=employer).aggregate(t=Sum("amount"))["t"] or 0

    today = timezone.localdate()
    weeks = [(today - timedelta(days=7 * w + 6), today - timedelta(days=7 * w)) for w in range(4, -1, -1)]
    chart = {
        "labels": [start.strftime("%d %b") for start, end in weeks],
        "posted": [jobs.filter(published_at__date__range=(start, end)).count() for start, end in weeks],
        "hired": [applications.filter(status=Application.Status.ACCEPTED, decided_at__date__range=(start, end)).count()
                  for start, end in weeks],
    }
    totals = jobs.exclude(status__in=[Job.Status.DRAFT, Job.Status.CANCELLED]).aggregate(
        needed=Sum("workers_required"), hired=Sum("workers_recruited"))
    fill_rate = round(totals["hired"] * 100 / totals["needed"]) if totals["needed"] else None

    return render(request, "jobs/employer/dashboard.html", {
        "employer": employer,
        "active_jobs": jobs.filter(status__in=Job.ACTIVE_STATUSES).count(),
        "applications_received": applications.count(),
        "new_applications": applications.filter(status=Application.Status.APPLIED).count(),
        "workers_hired": jobs.aggregate(t=Sum("workers_recruited"))["t"] or 0,
        "total_spent": wages_paid + fees,
        "wages_paid": wages_paid,
        "posting_fees": fees,
        "recent_applications": applications.select_related("worker__user", "job")[:8],
        "recent_jobs": jobs[:5],
        "free_posting_available": not PostingFee.objects.filter(employer=employer).exists(),
        "chart": chart,
        "fill_rate": fill_rate,
    })

@employer_required
def post_job(request):
    form = JobForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        job = form.save(commit=False)
        job.employer = request.user.employer_profile
        job.save()                                   # saved as a DRAFT; workers cannot see it yet
        return redirect("jobs:confirm", pk=job.pk)   # next step: show the posting fee
    return render(request, "accounts/form_page.html", {
        "form": form, "title": "Post a Job", "button": "Continue: see the posting fee",
        "subtitle": "Describe the work and say how many workers you need. You will see the posting fee before the job goes live."})

@employer_required
def confirm_job(request, pk):
    job = _own_job(request, pk, status=Job.Status.DRAFT)
    quote = quote_posting_fee(job.employer, job.workers_required)
    if request.method == "POST":
        try:
            services.publish_job(job)
            messages.success(request, f"'{job.title}' is now live. Workers can see it and apply.")
        except ValidationError as error:
            messages.error(request, error.messages[0])
        return redirect("jobs:my_jobs")
    return render(request, "jobs/employer/confirm_job.html", {"job": job, "quote": quote})

@employer_required
def edit_job(request, pk):
    job = _own_job(request, pk)
    if job.status not in (Job.Status.DRAFT, *Job.RECRUITING_STATUSES):
        messages.error(request, "A job that has started, finished or been cancelled can no longer be edited.")
        return redirect("jobs:my_jobs")
    form = JobForm(request.POST or None, request.FILES or None, instance=job)
    if request.method == "POST" and form.is_valid():
        job = form.save()
        services.refresh_job_status(job)   # e.g. raising the number of workers re-opens a FULL job
        if job.status == Job.Status.DRAFT:
            return redirect("jobs:confirm", pk=job.pk)
        messages.success(request, "Job updated.")
        return redirect("jobs:my_jobs")
    return render(request, "accounts/form_page.html", {
        "form": form, "title": f"Edit: {job.title}", "button": "Save changes",
        "subtitle": "Changes are shown to workers straight away."})

@employer_required
@require_POST
def job_action(request, pk):

    job = _own_job(request, pk)
    action = request.POST.get("action")
    try:
        if action == "toggle_recruitment":
            services.toggle_recruitment(job)
            messages.success(request, "Applications are now closed." if job.recruitment_closed else "Applications are open again.")
        elif action in services.JOB_ACTIONS:
            services.change_job_status(job, action)
            messages.success(request, f"Job updated: {job.get_status_display()}.")
        else:
            messages.error(request, "Unknown action.")
    except ValidationError as error:
        messages.error(request, error.messages[0])
    return redirect(safe_next(request, "jobs:my_jobs"))

@employer_required
def my_jobs(request):
    jobs = (request.user.employer_profile.jobs.select_related("category")
            .annotate(applicant_count=Count("applications", distinct=True),
                      new_count=Count("applications", filter=Q(applications__status="applied"), distinct=True)))
    status = request.GET.get("status", "")
    if status in Job.Status.values:
        jobs = jobs.filter(status=status)
    return render(request, "jobs/employer/my_jobs.html", {"jobs": jobs, "status": status, "statuses": Job.Status.choices})


@employer_required
def job_applicants(request, pk):
    job = _own_job(request, pk)
    applications = (job.applications.select_related("worker__user")
                    .prefetch_related("worker__skills")
                    .annotate(worker_rating=Avg("worker__applications__ratings__score",
                                                filter=Q(worker__applications__ratings__given_by="employer")),
                              worker_jobs_done=Count("worker__applications", distinct=True,
                                                     filter=Q(worker__applications__status="accepted",
                                                              worker__applications__job__status="completed"))))
    status = request.GET.get("status", "")
    if status in Application.Status.values:
        applications = applications.filter(status=status)
    return render(request, "jobs/employer/applicants.html", {
        "job": job, "applications": applications, "status": status, "statuses": Application.Status.choices})

@employer_required
@require_POST
def application_decision(request, pk):

    application = get_object_or_404(Application.objects.select_related("job"), pk=pk,
                                    job__employer=request.user.employer_profile)
    try:
        services.decide_application(application, request.POST.get("decision"))
        messages.success(request, "Done. The worker has been notified.")
    except ValidationError as error:
        messages.error(request, error.messages[0])
    return redirect("jobs:applicants", pk=application.job_id)

@employer_required
def find_workers(request):
    workers = (WorkerProfile.objects.select_related("user").prefetch_related("skills")
               .annotate(avg_rating=Avg("applications__ratings__score",
                                        filter=Q(applications__ratings__given_by="employer")),
                         rating_count=Count("applications__ratings", distinct=True,
                                            filter=Q(applications__ratings__given_by="employer"))))
    q = request.GET.get("q", "").strip()
    location = request.GET.get("location", "").strip()
    category = request.GET.get("category", "")
    if q:
        workers = workers.filter(Q(user__first_name__icontains=q) | Q(bio__icontains=q))
    if location:
        workers = workers.filter(location__icontains=location)
    if category.isdigit():
        workers = workers.filter(skills__id=int(category))
    if request.GET.get("available"):
        workers = workers.filter(is_available=True)
    if request.GET.get("verified"):
        workers = workers.filter(user__is_verified=True)

    page = Paginator(workers.order_by("-user__is_verified", "-avg_rating", "user__first_name"), 12).get_page(request.GET.get("page"))
    query = request.GET.copy()
    query.pop("page", None)
    return render(request, "jobs/employer/find_workers.html", {
        "page": page, "categories": Category.objects.all(), "querystring": query.urlencode(),
        "q": q, "location": location, "category": category})