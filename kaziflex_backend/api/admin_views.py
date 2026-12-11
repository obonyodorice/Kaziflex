from datetime import timedelta

from django.db import transaction
from django.db.models import Case, Count, IntegerField, Q, Sum, Value, When
from django.db.models.functions import TruncMonth
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User, WorkerProfile
from accounts.notifications import notify
from accounts.verification import approve_id, reject_id
from billing.models import MpesaPayment, PostingFee, Subscription
from billing.services import activate_subscription, revenue_totals
from jobs.models import Application, Complaint, Job

from .permissions import IsPlatformAdmin
from .serializers import AdminComplaintSerializer, AdminJobSerializer, AdminSubscriptionSerializer, AdminUserSerializer
from .views import fail


def _activity_feed():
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


class AdminDashboardView(APIView):
    permission_classes = [IsPlatformAdmin]

    def get(self, request):
        today = timezone.localdate()
        last_month = today - timedelta(days=30)
        real_users = User.objects.exclude(is_superuser=True)
        posted = Job.objects.exclude(status=Job.Status.DRAFT)
        revenue = {key: float(value) for key, value in revenue_totals().items()}
        status_counts = {row["status"]: row["n"] for row in posted.values("status").annotate(n=Count("id"))}

        weeks = [(today - timedelta(days=7 * w + 6), today - timedelta(days=7 * w)) for w in range(4, -1, -1)]
        chart = {
            "labels": [start.strftime("%d %b") for start, end in weeks],
            "users": [real_users.filter(date_joined__date__range=(s, e)).count() for s, e in weeks],
            "jobs": [Job.objects.filter(published_at__date__range=(s, e)).count() for s, e in weeks],
            "applications": [Application.objects.filter(applied_at__date__range=(s, e)).count() for s, e in weeks],
        }

        by_category = list(posted.values("category__name").annotate(n=Count("id")).order_by("-n"))
        category_total = sum(row["n"] for row in by_category)
        category_rows = [{"name": row["category__name"], "n": row["n"]} for row in by_category[:4]]
        others = sum(row["n"] for row in by_category[4:])
        if others:
            category_rows.append({"name": "Others", "n": others})
        for row in category_rows:
            row["pct"] = round(row["n"] * 100 / category_total) if category_total else 0

        worker_count = User.objects.filter(role=User.Role.WORKER).count()
        employer_count = User.objects.filter(role=User.Role.EMPLOYER).count()
        admin_count = User.objects.filter(Q(role=User.Role.ADMIN) | Q(is_superuser=True)).count()

        flagged = Job.objects.filter(moderation=Job.Moderation.FLAGGED).count()
        open_complaints = Complaint.objects.filter(status__in=["open", "investigating"]).count()
        pending_subscriptions = Subscription.objects.filter(status=Subscription.Status.PENDING).count()

        queue = (posted.exclude(moderation=Job.Moderation.REMOVED).select_related("category", "employer__user")
                 .annotate(flag_first=Case(When(moderation=Job.Moderation.FLAGGED, then=Value(0)),
                                           default=Value(1), output_field=IntegerField()))
                 .order_by("flag_first", "-created_at")[:4])

        by_month = (PostingFee.objects.exclude(status=PostingFee.Status.WAIVED)
                    .annotate(month=TruncMonth("created_at")).values("month")
                    .annotate(total=Sum("amount"), jobs=Count("id")).order_by("-month")[:6])

        return Response({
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
            "by_month": [{"month": row["month"], "total": float(row["total"] or 0), "jobs": row["jobs"]} for row in by_month],
            "jobs_by_status": [{"status": value, "label": label, "count": status_counts.get(value, 0)}
                               for value, label in Job.Status.choices if value != Job.Status.DRAFT],
            "chart": chart,
            "category_rows": category_rows,
            "category_chart": {"labels": [r["name"] for r in category_rows], "values": [r["n"] for r in category_rows]},
            "user_chart": {"labels": ["Workers", "Employers", "Admins"], "values": [worker_count, employer_count, admin_count]},
            "activity": _activity_feed(),
            "queue": AdminJobSerializer(queue, many=True, context={"request": request}).data,
        })


class AdminUsersView(APIView):
    permission_classes = [IsPlatformAdmin]

    def get(self, request):
        users = (User.objects.exclude(is_superuser=True).select_related("employer_profile", "worker_profile")
                 .order_by("-date_joined"))
        role = request.query_params.get("role", "")
        verified = request.query_params.get("verified", "")
        q = request.query_params.get("q", "").strip()
        if role in (User.Role.WORKER, User.Role.EMPLOYER):
            users = users.filter(role=role)
        if verified in ("yes", "no"):
            users = users.filter(is_verified=(verified == "yes"))
        if q:
            users = users.filter(Q(first_name__icontains=q) | Q(phone__icontains=q))
        return Response({"results": AdminUserSerializer(users[:100], many=True).data})


class AdminUserActionView(APIView):
    permission_classes = [IsPlatformAdmin]

    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk, is_superuser=False)
        if user.pk == request.user.pk:
            fail("You cannot change your own account.")
        action = request.data.get("action")
        worker = user.worker_profile if user.is_worker and hasattr(user, "worker_profile") else None
        if action == "verify" and worker:
            if not worker.id_photo:
                fail("This worker has not sent a photo of their ID yet.")
            approve_id(worker)
            user.refresh_from_db()
            return Response(AdminUserSerializer(user).data)
        if action == "reject_id" and worker:
            if not worker.id_photo:
                fail("This worker has not sent a photo of their ID yet.")
            reject_id(worker, str(request.data.get("note", "")).strip())
            user.refresh_from_db()
            return Response(AdminUserSerializer(user).data)
        if action == "verify":
            user.is_verified = True
            notify(user, "Account verified", "Your KaziFlex account has been verified. You now show a verified badge.")
        elif action == "unverify":
            user.is_verified = False
            if worker:
                worker.id_status = worker.IdStatus.NONE
                worker.save(update_fields=["id_status"])
        elif action == "suspend":
            user.is_active = False
        elif action == "reactivate":
            user.is_active = True
        else:
            fail("Unknown action.")
        user.save(update_fields=["is_verified", "is_active"])
        return Response(AdminUserSerializer(user).data)


class AdminUserIdPhotoView(APIView):
    permission_classes = [IsPlatformAdmin]

    def get(self, request, pk):
        worker = get_object_or_404(WorkerProfile, user_id=pk)
        if not worker.id_photo:
            raise Http404
        return FileResponse(worker.id_photo.open("rb"), headers={"Cache-Control": "private, no-store"})


class AdminJobsView(APIView):
    permission_classes = [IsPlatformAdmin]

    def get(self, request):
        jobs = Job.objects.exclude(status=Job.Status.DRAFT).select_related("employer__user", "category")
        moderation = request.query_params.get("moderation", "")
        status = request.query_params.get("status", "")
        if moderation in Job.Moderation.values:
            jobs = jobs.filter(moderation=moderation)
        if status in Job.Status.values:
            jobs = jobs.filter(status=status)
        return Response({
            "results": AdminJobSerializer(jobs[:100], many=True, context={"request": request}).data,
            "moderations": [{"value": v, "label": l} for v, l in Job.Moderation.choices],
            "statuses": [{"value": v, "label": l} for v, l in Job.Status.choices],
        })


class AdminJobModerateView(APIView):
    permission_classes = [IsPlatformAdmin]

    def post(self, request, pk):
        job = get_object_or_404(Job, pk=pk)
        action = request.data.get("action")
        states = {"approve": Job.Moderation.APPROVED, "flag": Job.Moderation.FLAGGED, "remove": Job.Moderation.REMOVED}
        if action not in states:
            fail("Unknown action.")
        job.moderation = states[action]
        job.admin_note = str(request.data.get("note", ""))[:200]
        job.save(update_fields=["moderation", "admin_note", "updated_at"])
        if action != "approve":
            notify(job.employer.user, "Your job needs attention",
                   f"'{job.title}' was {job.get_moderation_display().lower()}. {job.admin_note}".strip())
        return Response(AdminJobSerializer(job, context={"request": request}).data)


class AdminSubscriptionsView(APIView):
    permission_classes = [IsPlatformAdmin]

    def get(self, request):
        subscriptions = Subscription.objects.select_related("employer__user", "plan")
        status = request.query_params.get("status", "")
        if status in Subscription.Status.values:
            subscriptions = subscriptions.filter(status=status)
        return Response({
            "results": AdminSubscriptionSerializer(subscriptions, many=True, context={"request": request}).data,
            "statuses": [{"value": v, "label": l} for v, l in Subscription.Status.choices],
        })


class AdminSubscriptionActionView(APIView):
    permission_classes = [IsPlatformAdmin]

    @transaction.atomic
    def post(self, request, pk):
        subscription = get_object_or_404(Subscription.objects.select_for_update(), pk=pk)
        if subscription.mpesa_payments.filter(status__in=MpesaPayment.OPEN_STATUSES).exists():
            fail("Wait for the M-Pesa payment to finish before changing this subscription.")
        action = request.data.get("action")
        if action == "activate" and subscription.status == Subscription.Status.PENDING:
            activate_subscription(subscription)
        elif action == "cancel" and subscription.status in (Subscription.Status.PENDING, Subscription.Status.ACTIVE):
            subscription.status = Subscription.Status.CANCELLED
            subscription.save(update_fields=["status"])
        else:
            fail("That action is not possible for this subscription.")
        return Response(AdminSubscriptionSerializer(subscription, context={"request": request}).data)


class AdminComplaintsView(APIView):
    permission_classes = [IsPlatformAdmin]

    def get(self, request):
        complaints = Complaint.objects.select_related("filed_by", "job")
        status = request.query_params.get("status", "")
        if status in Complaint.Status.values:
            complaints = complaints.filter(status=status)
        return Response({
            "results": AdminComplaintSerializer(complaints, many=True).data,
            "statuses": [{"value": v, "label": l} for v, l in Complaint.Status.choices],
        })


class AdminComplaintUpdateView(APIView):
    permission_classes = [IsPlatformAdmin]

    def post(self, request, pk):
        complaint = get_object_or_404(Complaint.objects.select_related("filed_by", "job"), pk=pk)
        status = request.data.get("status")
        if status not in Complaint.Status.values:
            fail("Choose a valid status.")
        complaint.status = status
        complaint.admin_notes = str(request.data.get("admin_notes", ""))
        if status in (Complaint.Status.RESOLVED, Complaint.Status.DISMISSED):
            complaint.resolved_at = timezone.now()
        complaint.save()
        notify(complaint.filed_by, "Complaint update",
               f"Your complaint '{complaint.subject}' is now: {complaint.get_status_display()}.")
        return Response(AdminComplaintSerializer(complaint).data)
