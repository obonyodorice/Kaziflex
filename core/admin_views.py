"""The ADMINISTRATOR portal (separate from Django's own /django-admin/ site)."""
from datetime import timedelta

from django.contrib import messages
from django.db.models import Case, Count, IntegerField, Q, Sum, Value, When
from django.db.models.functions import TruncMonth
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import admin_required
from accounts.models import User
from accounts.notifications import notify
from billing.models import PostingFee, Subscription
from billing.services import revenue_totals
from jobs.models import Application, Complaint, Job

from .http import safe_next


def _activity_feed():
    """The latest things that happened on the platform, newest first (users, jobs, applications, complaints, plans)."""
    events = []
    for u in User.objects.exclude(is_superuser=True).order_by("-date_joined")[:5]:
        events.append({"when": u.date_joined, "icon": "bi-person-plus-fill", "tone": "primary",
                       "title": f"New {u.get_role_display().lower()} registered", "detail": u.display_name})
    for j in Job.objects.filter(published_at__isnull=False).select_related("employer").order_by("-published_at")[:5]:
        events.append({"when": j.published_at, "icon": "bi-briefcase-fill", "tone": "success",
                       "title": "New job posted", "detail": f"{j.title} - {j.employer.business_name}"})
    for a in Application.objects.select_related("worker__user", "job").order_by("-applied_at")[:5]:
        events.append({"when": a.applied_at, "icon": "bi-send-fill", "tone": "warning",
                       "title": "New application", "detail": f"{a.worker.user.display_name} applied for {a.job.title}"})
    for c in Complaint.objects.select_related("filed_by").order_by("-created_at")[:5]:
        events.append({"when": c.created_at, "icon": "bi-exclamation-circle-fill", "tone": "danger",
                       "title": "New complaint", "detail": c.subject})
    for sub in Subscription.objects.select_related("employer", "plan").order_by("-created_at")[:3]:
        events.append({"when": sub.created_at, "icon": "bi-credit-card-fill", "tone": "purple",
                       "title": "Subscription requested", "detail": f"{sub.employer.business_name} - {sub.plan.name}"})
    events.sort(key=lambda e: e["when"], reverse=True)
    return events[:7]


@admin_required
def admin_dashboard(request):
    today = timezone.localdate()
    last_month = today - timedelta(days=30)
    real_users = User.objects.exclude(is_superuser=True)
    posted = Job.objects.exclude(status=Job.Status.DRAFT)
    revenue = revenue_totals()
    status_counts = {row["status"]: row["n"] for row in posted.values("status").annotate(n=Count("id"))}

    # Platform Overview chart: the last 5 weeks, one point per week.
    weeks = [(today - timedelta(days=7 * w + 6), today - timedelta(days=7 * w)) for w in range(4, -1, -1)]
    chart = {
        "labels": [start.strftime("%d %b") for start, end in weeks],
        "users": [real_users.filter(date_joined__date__range=(s, e)).count() for s, e in weeks],
        "jobs": [Job.objects.filter(published_at__date__range=(s, e)).count() for s, e in weeks],
        "applications": [Application.objects.filter(applied_at__date__range=(s, e)).count() for s, e in weeks],
    }

    # Top job categories (top 4, the rest are grouped as "Others").
    by_category = list(posted.values("category__name").annotate(n=Count("id")).order_by("-n"))
    category_total = sum(row["n"] for row in by_category)
    category_rows = [{"name": row["category__name"], "n": row["n"]} for row in by_category[:4]]
    others = sum(row["n"] for row in by_category[4:])
    if others:
        category_rows.append({"name": "Others", "n": others})
    for row in category_rows:
        row["pct"] = round(row["n"] * 100 / category_total) if category_total else 0

    # Who is on the platform.
    worker_count = User.objects.filter(role=User.Role.WORKER).count()
    employer_count = User.objects.filter(role=User.Role.EMPLOYER).count()
    admin_count = User.objects.filter(Q(role=User.Role.ADMIN) | Q(is_superuser=True)).count()

    flagged = Job.objects.filter(moderation=Job.Moderation.FLAGGED).count()
    open_complaints = Complaint.objects.filter(status__in=["open", "investigating"]).count()
    pending_subscriptions = Subscription.objects.filter(status=Subscription.Status.PENDING).count()

    # Moderation queue: flagged jobs first, then the newest posts.
    queue = (posted.exclude(moderation=Job.Moderation.REMOVED).select_related("category", "employer")
             .annotate(flag_first=Case(When(moderation=Job.Moderation.FLAGGED, then=Value(0)),
                                       default=Value(1), output_field=IntegerField()))
             .order_by("flag_first", "-created_at")[:4])

    return render(request, "core/admin/dashboard.html", {
        "worker_count": worker_count, "employer_count": employer_count, "admin_count": admin_count,
        "total_users": worker_count + employer_count,
        "users_30d": real_users.filter(date_joined__date__gte=last_month).count(),
        "job_count": posted.count(),
        "jobs_30d": Job.objects.filter(published_at__date__gte=last_month).count(),
        "active_jobs": posted.filter(status__in=Job.ACTIVE_STATUSES).count(),
        "completed_jobs": status_counts.get(Job.Status.COMPLETED, 0),
        "applications_total": Application.objects.count(),
        "workers_hired": Job.objects.aggregate(t=Sum("workers_recruited"))["t"] or 0,
        "unverified_count": real_users.exclude(role=User.Role.ADMIN).filter(is_verified=False).count(),
        "flagged_jobs": flagged, "open_complaints": open_complaints, "pending_subscriptions": pending_subscriptions,
        "pending_total": flagged + open_complaints + pending_subscriptions,
        "revenue": revenue, "total_revenue": revenue["fees_paid"] + revenue["subscriptions"],
        "free_postings": PostingFee.objects.filter(reason=PostingFee.Reason.INTRO_FREE).count(),
        "by_month": (PostingFee.objects.exclude(status=PostingFee.Status.WAIVED)
                     .annotate(month=TruncMonth("created_at")).values("month")
                     .annotate(total=Sum("amount"), jobs=Count("id")).order_by("-month")[:6]),
        "jobs_by_status": [(label, status_counts.get(value, 0)) for value, label in Job.Status.choices
                           if value != Job.Status.DRAFT],
        "chart": chart,
        "category_rows": category_rows,
        "category_chart": {"labels": [r["name"] for r in category_rows], "values": [r["n"] for r in category_rows]},
        "user_chart": {"labels": ["Workers", "Employers", "Admins"], "values": [worker_count, employer_count, admin_count]},
        "activity": _activity_feed(),
        "queue": queue,
    })


# ------------------------------------------------------------------ users and verification
@admin_required
def admin_users(request):
    users = (User.objects.exclude(is_superuser=True).select_related("employer_profile", "worker_profile")
             .order_by("-date_joined"))
    role = request.GET.get("role", "")
    verified = request.GET.get("verified", "")
    q = request.GET.get("q", "").strip()
    if role in (User.Role.WORKER, User.Role.EMPLOYER):
        users = users.filter(role=role)
    if verified in ("yes", "no"):
        users = users.filter(is_verified=(verified == "yes"))
    if q:
        users = users.filter(Q(first_name__icontains=q) | Q(phone__icontains=q))
    return render(request, "core/admin/users.html", {"users": users[:100], "role": role, "verified": verified, "q": q})


@admin_required
@require_POST
def admin_user_action(request, pk):
    user = get_object_or_404(User, pk=pk, is_superuser=False)
    action = request.POST.get("action")
    if action == "verify":
        user.is_verified = True
        notify(user, "Account verified", "Your KaziFlex account has been verified. You now show a verified badge.")
    elif action == "unverify":
        user.is_verified = False
    elif action == "suspend":
        user.is_active = False
    elif action == "reactivate":
        user.is_active = True
    else:
        messages.error(request, "Unknown action.")
        return redirect("core:admin_users")
    user.save(update_fields=["is_verified", "is_active"])
    messages.success(request, f"{user.display_name}: {action} done.")
    return redirect(safe_next(request, "core:admin_users"))


# ------------------------------------------------------------------ job moderation
@admin_required
def admin_jobs(request):
    jobs = Job.objects.exclude(status=Job.Status.DRAFT).select_related("employer", "category")
    moderation = request.GET.get("moderation", "")
    status = request.GET.get("status", "")
    if moderation in Job.Moderation.values:
        jobs = jobs.filter(moderation=moderation)
    if status in Job.Status.values:
        jobs = jobs.filter(status=status)
    return render(request, "core/admin/jobs.html", {
        "jobs": jobs[:100], "moderation": moderation, "status": status,
        "moderations": Job.Moderation.choices, "statuses": Job.Status.choices})


@admin_required
@require_POST
def admin_job_moderate(request, pk):
    job = get_object_or_404(Job, pk=pk)
    action = request.POST.get("action")
    states = {"approve": Job.Moderation.APPROVED, "flag": Job.Moderation.FLAGGED, "remove": Job.Moderation.REMOVED}
    if action not in states:
        messages.error(request, "Unknown action.")
        return redirect("core:admin_jobs")
    job.moderation = states[action]
    job.admin_note = request.POST.get("note", "")[:200]
    job.save(update_fields=["moderation", "admin_note", "updated_at"])
    if action != "approve":
        notify(job.employer.user, "Your job needs attention",
               f"'{job.title}' was {job.get_moderation_display().lower()}. {job.admin_note}".strip())
    messages.success(request, f"'{job.title}': {job.get_moderation_display()}.")
    return redirect(safe_next(request, "core:admin_jobs"))


# ------------------------------------------------------------------ subscriptions
@admin_required
def admin_subscriptions(request):
    subscriptions = Subscription.objects.select_related("employer__user", "plan")
    status = request.GET.get("status", "")
    if status in Subscription.Status.values:
        subscriptions = subscriptions.filter(status=status)
    return render(request, "core/admin/subscriptions.html", {
        "subscriptions": subscriptions, "status": status, "statuses": Subscription.Status.choices})


@admin_required
@require_POST
def admin_subscription_action(request, pk):
    subscription = get_object_or_404(Subscription, pk=pk)
    action = request.POST.get("action")
    if action == "activate" and subscription.status == Subscription.Status.PENDING:
        today = timezone.localdate()
        subscription.status, subscription.started_on = Subscription.Status.ACTIVE, today
        subscription.expires_on = today + timedelta(days=30)
        notify(subscription.employer.user, "Subscription active",
               f"Your {subscription.plan.name} plan is active until {subscription.expires_on:%d %b %Y}.")
    elif action == "cancel" and subscription.status in (Subscription.Status.PENDING, Subscription.Status.ACTIVE):
        subscription.status = Subscription.Status.CANCELLED
    else:
        messages.error(request, "That action is not possible for this subscription.")
        return redirect("core:admin_subscriptions")
    subscription.save()
    messages.success(request, "Subscription updated.")
    return redirect("core:admin_subscriptions")


# ------------------------------------------------------------------ complaints and disputes
@admin_required
def admin_complaints(request):
    complaints = Complaint.objects.select_related("filed_by", "job")
    status = request.GET.get("status", "")
    if status in Complaint.Status.values:
        complaints = complaints.filter(status=status)
    return render(request, "core/admin/complaints.html", {
        "complaints": complaints, "status": status, "statuses": Complaint.Status.choices})


@admin_required
@require_POST
def admin_complaint_update(request, pk):
    complaint = get_object_or_404(Complaint, pk=pk)
    status = request.POST.get("status")
    if status not in Complaint.Status.values:
        messages.error(request, "Choose a valid status.")
        return redirect("core:admin_complaints")
    complaint.status = status
    complaint.admin_notes = request.POST.get("admin_notes", "")
    if status in (Complaint.Status.RESOLVED, Complaint.Status.DISMISSED):
        complaint.resolved_at = timezone.now()
    complaint.save()
    notify(complaint.filed_by, "Complaint update", f"Your complaint '{complaint.subject}' is now: {complaint.get_status_display()}.")
    messages.success(request, "Complaint updated.")
    return redirect("core:admin_complaints")