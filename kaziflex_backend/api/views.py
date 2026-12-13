from datetime import timedelta

from django.contrib.auth import authenticate
from django.db import transaction
from django.db.models import Avg, Case, Count, IntegerField, Q, Sum, Value, When
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.exceptions import ValidationError
from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import EmployerProfile, User, WorkerProfile
from accounts.notifications import notify
from accounts.utils import looks_like_phone, normalize_phone
from billing.models import FeeTier, MpesaPayment, PostingFee, Plan, Subscription
from billing.payments import job_fee
from billing.services import current_subscription
from core.models import Category, Testimonial
from jobs import services
from jobs.forms import JobFilterForm
from jobs.models import Application, Job
from workforce.models import Attendance, Rating, WagePayment
from workforce.services import application_money, job_payment_summary

from .pagination import JobPagination, StandardPagination
from .payment_views import latest_payment
from .permissions import IsEmployer, IsEmployerOrAdmin, IsWorker
from .serializers import (
    ApplicationSerializer, AttendanceSerializer, AttendanceWriteSerializer, CategorySerializer, ComplaintSerializer,
    EmployerProfileSerializer, FeeTierSerializer, JobDetailSerializer, JobSerializer, JobWriteSerializer,
    LoginSerializer, NotificationSerializer, PaymentSerializer, PlanSerializer, PostingFeeSerializer,
    RatingSerializer, RegisterSerializer, ReviewSerializer, SubscriptionSerializer, TestimonialSerializer,
    UserSerializer, WorkerCardSerializer, WorkerProfileSerializer,
)


def fail(message):
    raise ValidationError({"detail": message})


def _own_job(request, pk, **extra):
    return get_object_or_404(Job, pk=pk, employer=request.user.employer_profile, **extra)


def _hired(request):
    return (Application.objects.filter(job__employer=request.user.employer_profile, status=Application.Status.ACCEPTED)
            .select_related("worker__user", "job__category", "job__employer__user")
            .prefetch_related("attendance_records", "payments", "mpesa_payments", "ratings"))


def _token_response(user, request, status_code=200):
    token, _ = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "user": UserSerializer(user, context={"request": request}).data}, status=status_code)


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, role):
        if role not in (User.Role.WORKER, User.Role.EMPLOYER):
            raise Http404
        serializer = RegisterSerializer(data=request.data, context={"role": role, "request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return _token_response(user, request, status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        raw = serializer.validated_data["phone"].strip()
        username = normalize_phone(raw) if looks_like_phone(raw) else raw
        user = authenticate(request=request, username=username, password=serializer.validated_data["password"])
        if user is None:
            fail("Wrong phone number or password.")
        return _token_response(user, request)


class LogoutView(APIView):
    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user, context={"request": request}).data)


class ProfileView(APIView):
    def _serializer(self, request, **kwargs):
        user = request.user
        if user.is_worker:
            return WorkerProfileSerializer(user.worker_profile, context={"request": request}, **kwargs)
        if user.is_employer:
            return EmployerProfileSerializer(user.employer_profile, context={"request": request}, **kwargs)
        raise Http404

    def get(self, request):
        return Response(self._serializer(request).data)

    def patch(self, request):
        serializer = self._serializer(request, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class HomeView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        today = timezone.localdate()
        open_now = Q(jobs__moderation=Job.Moderation.APPROVED, jobs__published_at__isnull=False,
                     jobs__status__in=[Job.Status.OPEN, Job.Status.ALMOST_FULL], jobs__job_date__gte=today)
        featured = (Job.objects.visible().exclude(status=Job.Status.FULL)
                    .select_related("category", "employer__user").order_by("job_date", "-created_at")[:6])
        ctx = {"request": request}
        return Response({
            "categories": CategorySerializer(Category.objects.annotate(open_jobs=Count("jobs", filter=open_now, distinct=True)), many=True, context=ctx).data,
            "featured_jobs": JobSerializer(featured, many=True, context=ctx).data,
            "fee_tiers": FeeTierSerializer(FeeTier.objects.all(), many=True).data,
            "plans": PlanSerializer(Plan.objects.filter(is_active=True), many=True).data,
            "testimonials": TestimonialSerializer(Testimonial.objects.filter(is_published=True)[:3], many=True, context=ctx).data,
        })


class CategoryListView(ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = CategorySerializer
    queryset = Category.objects.all()
    pagination_class = None


class PlansView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"plans": PlanSerializer(Plan.objects.filter(is_active=True), many=True).data,
                         "fee_tiers": FeeTierSerializer(FeeTier.objects.all(), many=True).data})


class JobListView(ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = JobSerializer
    pagination_class = JobPagination

    def get_queryset(self):
        form = JobFilterForm(self.request.query_params)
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
        return jobs.annotate(
            is_full=Case(When(status=Job.Status.FULL, then=Value(1)), default=Value(0), output_field=IntegerField())
        ).order_by("is_full", "job_date", "-created_at")

    def paginate_queryset(self, queryset):
        page = super().paginate_queryset(queryset)
        user = self.request.user
        if page is not None and user.is_authenticated and user.is_worker:
            mine = dict(Application.objects.filter(worker=user.worker_profile, job__in=list(page)).values_list("job_id", "status"))
            for job in page:
                job.my_status = mine.get(job.pk)
        return page


class JobDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        job = get_object_or_404(Job.objects.select_related("category", "employer__user"), pk=pk)
        user = request.user
        is_owner = user.is_authenticated and user.is_employer and job.employer.user_id == user.id
        mine = None
        if user.is_authenticated and user.is_worker:
            mine = Application.objects.filter(job=job, worker=user.worker_profile).first()
        is_admin = user.is_authenticated and user.is_platform_admin
        if not (Job.objects.visible().filter(pk=job.pk).exists() or is_owner or mine or is_admin):
            raise Http404
        similar = (Job.objects.visible().filter(category=job.category).exclude(pk=job.pk)
                   .exclude(status=Job.Status.FULL).select_related("category", "employer__user")[:3])
        ctx = {"request": request}
        data = dict(JobDetailSerializer(job, context=ctx).data)
        data["similar_jobs"] = JobSerializer(similar, many=True, context=ctx).data
        return Response(data)


class ApplyView(APIView):
    permission_classes = [IsWorker]

    def post(self, request, pk):
        job = get_object_or_404(Job, pk=pk)
        note = str(request.data.get("note", ""))[:300]
        application = services.apply_to_job(job, request.user.worker_profile, note)
        return Response(ApplicationSerializer(application, context={"request": request}).data, status=status.HTTP_201_CREATED)


class WithdrawView(APIView):
    permission_classes = [IsWorker]

    def post(self, request, pk):
        application = get_object_or_404(Application, pk=pk, worker=request.user.worker_profile)
        services.withdraw_application(application)
        application.refresh_from_db()
        return Response(ApplicationSerializer(application, context={"request": request}).data)


class WorkerDashboardView(APIView):
    permission_classes = [IsWorker]

    def get(self, request):
        worker = request.user.worker_profile
        applications = worker.applications.select_related("job__category", "job__employer__user", "worker__user")
        accepted = applications.filter(status=Application.Status.ACCEPTED)
        open_jobs = (Job.objects.visible().exclude(status=Job.Status.FULL).exclude(applications__worker=worker)
                     .select_related("category", "employer__user"))
        matching = open_jobs.filter(category__in=worker.skills.all())
        recommended = (matching if matching.exists() else open_jobs).order_by("job_date")[:6]
        ctx = {"request": request}
        return Response({
            "profile": WorkerProfileSerializer(worker, context=ctx).data,
            "pending_count": applications.filter(status__in=["applied", "shortlisted"]).count(),
            "application_count": applications.exclude(status="withdrawn").count(),
            "completed_count": accepted.filter(job__status=Job.Status.COMPLETED).count(),
            "active_count": accepted.filter(job__status__in=Job.ACTIVE_STATUSES).count(),
            "total_paid": float(WagePayment.objects.filter(application__worker=worker).aggregate(t=Sum("amount"))["t"] or 0),
            "needs_skills": not worker.skills.exists(),
            "recommended_jobs": JobSerializer(recommended, many=True, context=ctx).data,
            "active_assignments": ApplicationSerializer(accepted.filter(job__status__in=Job.ACTIVE_STATUSES)[:5], many=True, context=ctx).data,
            "recent_applications": ApplicationSerializer(applications[:5], many=True, context=ctx).data,
            "notifications": NotificationSerializer(request.user.notifications.all()[:5], many=True).data,
        })


class WorkerApplicationsView(APIView):
    permission_classes = [IsWorker]

    def get(self, request):
        mine = (request.user.worker_profile.applications
                .select_related("job__category", "job__employer__user", "worker__user")
                .prefetch_related("attendance_records", "payments", "mpesa_payments", "ratings"))
        accepted = mine.filter(status=Application.Status.ACCEPTED)
        tabs = {
            "all": mine,
            "pending": mine.filter(status__in=[Application.Status.APPLIED, Application.Status.SHORTLISTED]),
            "active": accepted.filter(job__status__in=Job.ACTIVE_STATUSES),
            "completed": accepted.filter(job__status=Job.Status.COMPLETED),
        }
        tab = request.query_params.get("tab", "all")
        if tab not in tabs:
            tab = "all"
        labels = [("all", "All"), ("pending", "Pending"), ("active", "Active"), ("completed", "Completed")]
        return Response({
            "tab": tab,
            "tabs": [{"key": key, "label": label, "count": tabs[key].count()} for key, label in labels],
            "results": ApplicationSerializer(tabs[tab], many=True, context={"request": request}).data,
        })


class EmployerDashboardView(APIView):
    permission_classes = [IsEmployer]

    def get(self, request):
        employer = request.user.employer_profile
        jobs = employer.jobs.all()
        applications = Application.objects.filter(job__employer=employer)
        wages_paid = WagePayment.objects.filter(application__job__employer=employer).aggregate(t=Sum("amount"))["t"] or 0
        fees = PostingFee.objects.filter(employer=employer, status=PostingFee.Status.PAID).aggregate(t=Sum("amount"))["t"] or 0
        completed = jobs.filter(status=Job.Status.COMPLETED)
        today = timezone.localdate()
        weeks = [(today - timedelta(days=7 * w + 6), today - timedelta(days=7 * w)) for w in range(4, -1, -1)]
        totals = jobs.exclude(status__in=[Job.Status.DRAFT, Job.Status.CANCELLED]).aggregate(
            needed=Sum("workers_required"), hired=Sum("workers_recruited"))
        ctx = {"request": request}
        return Response({
            "profile": EmployerProfileSerializer(employer, context=ctx).data,
            "active_jobs": jobs.filter(status__in=Job.ACTIVE_STATUSES).count(),
            "completed_jobs": completed.count(),
            "completed_paid": sum(job_payment_summary(job)["all_paid"] for job in completed),
            "applications_received": applications.count(),
            "new_applications": applications.filter(status=Application.Status.APPLIED).count(),
            "workers_hired": jobs.aggregate(t=Sum("workers_recruited"))["t"] or 0,
            "wages_paid": float(wages_paid), "posting_fees": float(fees), "total_spent": float(wages_paid + fees),
            "fill_rate": round(totals["hired"] * 100 / totals["needed"]) if totals["needed"] else None,
            "free_posting_available": not PostingFee.objects.filter(employer=employer).exists(),
            "chart": {
                "labels": [start.strftime("%d %b") for start, end in weeks],
                "posted": [jobs.filter(published_at__date__range=(start, end)).count() for start, end in weeks],
                "hired": [applications.filter(status=Application.Status.ACCEPTED, decided_at__date__range=(start, end)).count() for start, end in weeks],
            },
            "recent_applications": ApplicationSerializer(applications.select_related("worker__user", "job__category", "job__employer__user")[:8], many=True, context=ctx).data,
            "recent_jobs": JobSerializer(jobs.select_related("category", "employer__user")[:5], many=True, context=ctx).data,
        })


class EmployerJobsView(APIView):
    permission_classes = [IsEmployer]

    def get(self, request):
        jobs = (request.user.employer_profile.jobs.select_related("category", "employer__user")
                .annotate(applicant_count=Count("applications", distinct=True),
                          new_count=Count("applications", filter=Q(applications__status="applied"), distinct=True)))
        state = request.query_params.get("status", "")
        if state in Job.Status.values:
            jobs = jobs.filter(status=state)
        return Response({"results": JobSerializer(jobs, many=True, context={"request": request}).data,
                         "statuses": [{"value": v, "label": l} for v, l in Job.Status.choices]})

    def post(self, request):
        serializer = JobWriteSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        job = serializer.save(employer=request.user.employer_profile)
        return Response(JobDetailSerializer(job, context={"request": request}).data, status=status.HTTP_201_CREATED)


class EmployerJobDetailView(APIView):
    permission_classes = [IsEmployer]

    def get(self, request, pk):
        job = _own_job(request, pk)
        return Response(JobDetailSerializer(job, context={"request": request}).data)

    @transaction.atomic
    def patch(self, request, pk):
        job = get_object_or_404(Job.objects.select_for_update(), pk=pk, employer=request.user.employer_profile)
        if not job.is_editable:
            fail("A job that has started, finished or been cancelled can no longer be edited.")
        if job.status == Job.Status.DRAFT and job.mpesa_payments.filter(status__in=MpesaPayment.OPEN_STATUSES).exists():
            fail("Wait for M-Pesa to confirm the posting fee before editing this job.")
        serializer = JobWriteSerializer(job, data=request.data, partial=True, context={"request": request})
        serializer.is_valid(raise_exception=True)
        job = serializer.save()
        services.refresh_job_status(job)
        return Response(JobDetailSerializer(job, context={"request": request}).data)


class JobFeeView(APIView):
    permission_classes = [IsEmployer]

    def get(self, request, pk):
        job = _own_job(request, pk)
        fee = getattr(job, "posting_fee", None)
        if job.status != Job.Status.DRAFT and fee is None:
            raise Http404
        quote = job_fee(job)
        return Response({
            "amount": float(quote["amount"]), "reason": quote["reason"], "explanation": quote["explanation"],
            "standard_fee": float(quote["standard_fee"]), "tier": quote["tier"].label if quote["tier"] else None,
            "fee_status": fee.status if fee else None, "payment": latest_payment(job),
        })


class JobPublishView(APIView):
    permission_classes = [IsEmployer]

    @transaction.atomic
    def post(self, request, pk):
        employer = EmployerProfile.objects.select_for_update().get(user=request.user)
        job = get_object_or_404(Job.objects.select_for_update(), pk=pk, employer=employer, status=Job.Status.DRAFT)
        quote = job_fee(job)
        if quote["amount"] > 0:
            fail("Pay the posting fee with M-Pesa to publish this job.")
        services.publish_job(job, quote)
        job.refresh_from_db()
        return Response(JobDetailSerializer(job, context={"request": request}).data)


class JobActionView(APIView):
    permission_classes = [IsEmployer]

    @transaction.atomic
    def post(self, request, pk):
        job = get_object_or_404(Job.objects.select_for_update(), pk=pk, employer=request.user.employer_profile)
        action = request.data.get("action")
        if action == "cancel" and job.status == Job.Status.DRAFT and job.mpesa_payments.filter(status__in=MpesaPayment.OPEN_STATUSES).exists():
            fail("Wait for M-Pesa to confirm the posting fee before cancelling this job.")
        if action == "toggle_recruitment":
            services.toggle_recruitment(job)
        elif action in services.JOB_ACTIONS:
            services.change_job_status(job, action)
        else:
            fail("Unknown action.")
        job.refresh_from_db()
        return Response(JobDetailSerializer(job, context={"request": request}).data)


class JobApplicantsView(APIView):
    permission_classes = [IsEmployer]

    def get(self, request, pk):
        job = _own_job(request, pk)
        applications = (job.applications.select_related("worker__user", "job__category", "job__employer__user")
                        .prefetch_related("worker__skills", "ratings"))
        state = request.query_params.get("status", "")
        if state in Application.Status.values:
            applications = applications.filter(status=state)
        ctx = {"request": request, "show_phone": True}
        return Response({
            "job": JobSerializer(job, context=ctx).data,
            "statuses": [{"value": v, "label": l} for v, l in Application.Status.choices],
            "results": ApplicationSerializer(applications, many=True, context=ctx).data,
        })


class DecideView(APIView):
    permission_classes = [IsEmployer]

    def post(self, request, pk):
        application = get_object_or_404(Application.objects.select_related("job"), pk=pk,
                                        job__employer=request.user.employer_profile)
        application = services.decide_application(application, request.data.get("decision"))
        return Response(ApplicationSerializer(application, context={"request": request, "show_phone": True}).data)


class FindWorkersView(ListAPIView):
    permission_classes = [IsEmployer]
    serializer_class = WorkerCardSerializer
    pagination_class = StandardPagination

    def get_queryset(self):
        params = self.request.query_params
        workers = (WorkerProfile.objects.select_related("user").prefetch_related("skills")
                   .annotate(avg_rating=Avg("applications__ratings__score", filter=Q(applications__ratings__given_by="employer"))))
        q, location, category = params.get("q", "").strip(), params.get("location", "").strip(), params.get("category", "")
        if q:
            workers = workers.filter(Q(user__first_name__icontains=q) | Q(bio__icontains=q))
        if location:
            workers = workers.filter(location__icontains=location)
        if category.isdigit():
            workers = workers.filter(skills__id=int(category))
        if params.get("available"):
            workers = workers.filter(is_available=True)
        if params.get("verified"):
            workers = workers.filter(user__is_verified=True)
        return workers.order_by("-user__is_verified", "-avg_rating", "user__first_name")


class WorkerDetailView(APIView):
    permission_classes = [IsEmployerOrAdmin]

    def get(self, request, pk):
        worker = get_object_or_404(WorkerProfile.objects.select_related("user").prefetch_related("skills"), pk=pk)
        reviews = Rating.objects.filter(application__worker=worker, given_by="employer").select_related("application__job__employer__user")[:10]
        can_see_phone = request.user.is_platform_admin or Application.objects.filter(
            worker=worker, job__employer=request.user.employer_profile).exists()
        return Response({
            "worker": WorkerCardSerializer(worker, context={"request": request, "show_phone": can_see_phone}).data,
            "reviews": ReviewSerializer(reviews, many=True).data,
            "can_see_phone": can_see_phone,
        })


class WorkforceView(APIView):
    permission_classes = [IsEmployer]

    def get(self, request):
        applications = _hired(request).order_by("-job__job_date", "job_id", "worker__user__first_name")
        state = request.query_params.get("status", "")
        if state in Job.Status.values:
            applications = applications.filter(job__status=state)
        ctx = {"request": request, "with_payments": True, "show_phone": True}
        rows = ApplicationSerializer(applications, many=True, context=ctx).data
        totals = {key: sum(r["money"][key] for r in rows if r["money"]) for key in ("earned", "paid", "balance")}
        return Response({"results": rows, "totals": totals,
                         "statuses": [{"value": v, "label": l} for v, l in Job.Status.choices]})


class AttendanceView(APIView):
    permission_classes = [IsEmployer]

    def get(self, request):
        jobs = (request.user.employer_profile.jobs.filter(workers_recruited__gt=0)
                .exclude(status__in=[Job.Status.DRAFT, Job.Status.CANCELLED]))
        chosen = request.query_params.get("job", "")
        job = jobs.filter(pk=int(chosen) if chosen.isdigit() else 0).first() or jobs.first()
        rows = []
        ctx = {"request": request, "with_attendance": True, "show_phone": True}
        if job:
            applications = (job.applications.filter(status=Application.Status.ACCEPTED)
                            .select_related("worker__user", "job__category", "job__employer__user")
                            .prefetch_related("attendance_records", "payments", "mpesa_payments", "ratings"))
            rows = ApplicationSerializer(applications, many=True, context=ctx).data
        return Response({"jobs": JobSerializer(jobs.select_related("category", "employer__user"), many=True, context=ctx).data,
                         "job": JobSerializer(job, context=ctx).data if job else None, "results": rows})


class MarkAttendanceView(APIView):
    permission_classes = [IsEmployer]

    def post(self, request, pk):
        application = get_object_or_404(Application.objects.select_related("job"), pk=pk,
                                        job__employer=request.user.employer_profile, status=Application.Status.ACCEPTED)
        serializer = AttendanceWriteSerializer(data=request.data, context={"application": application})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        record, _ = Attendance.objects.update_or_create(
            application=application, date=data["date"], defaults={"present": data.get("present", True), "hours": data.get("hours")})
        return Response(AttendanceSerializer(record).data)


class PaymentsView(APIView):
    permission_classes = [IsEmployer]

    def get(self, request, pk):
        application = get_object_or_404(_hired(request), pk=pk)
        return Response({"worker_name": application.worker.user.display_name, "job_title": application.job.title,
                         "money": {k: float(v) for k, v in application_money(application).items()},
                         "payments": PaymentSerializer(application.payments.all(), many=True).data})

    def post(self, request, pk):
        application = get_object_or_404(_hired(request), pk=pk)
        money = application_money(application)
        serializer = PaymentSerializer(data=request.data, context={"balance": money["balance"] - money["in_transit"]})
        serializer.is_valid(raise_exception=True)
        payment = serializer.save(application=application)
        notify(application.worker.user, "Payment recorded",
               f"{application.job.employer.display_name} recorded a payment of KES {payment.amount:,.0f} for '{application.job.title}'.",
               "/worker/jobs")
        return Response(PaymentSerializer(payment).data, status=status.HTTP_201_CREATED)


class RateView(APIView):
    def _load(self, request, pk):
        user = request.user
        if user.is_employer:
            application, given_by = get_object_or_404(_hired(request), pk=pk), Rating.GivenBy.EMPLOYER
        elif user.is_worker:
            application = get_object_or_404(Application.objects.select_related("job__employer", "worker__user"), pk=pk,
                                            worker=user.worker_profile, status=Application.Status.ACCEPTED)
            given_by = Rating.GivenBy.WORKER
        else:
            raise Http404
        if application.job.status != Job.Status.COMPLETED:
            fail("You can rate once the job is completed.")
        if application.ratings.filter(given_by=given_by).exists():
            fail("You have already rated this job.")
        return application, given_by

    def get(self, request, pk):
        application, given_by = self._load(request, pk)
        rated = application.worker.user.display_name if given_by == Rating.GivenBy.EMPLOYER else application.job.employer.display_name
        return Response({"rated_name": rated, "job_title": application.job.title})

    def post(self, request, pk):
        application, given_by = self._load(request, pk)
        serializer = RatingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(application=application, given_by=given_by)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class SubscriptionView(APIView):
    permission_classes = [IsEmployer]

    def get(self, request):
        employer = request.user.employer_profile
        current = current_subscription(employer)
        pending = employer.subscriptions.filter(status=Subscription.Status.PENDING).select_related("plan").first()
        return Response({
            "plans": PlanSerializer(Plan.objects.filter(is_active=True), many=True).data,
            "fee_tiers": FeeTierSerializer(FeeTier.objects.all(), many=True).data,
            "current": SubscriptionSerializer(current).data if current else None,
            "pending": SubscriptionSerializer(pending).data if pending else None,
            "current_payment": latest_payment(current),
            "pending_payment": latest_payment(pending),
            "posting_fees": PostingFeeSerializer(employer.posting_fees.select_related("job")[:10], many=True).data,
            "free_posting_available": not employer.posting_fees.exists(),
        })


class SubscribeView(APIView):
    permission_classes = [IsEmployer]

    @transaction.atomic
    def post(self, request, pk):
        plan = get_object_or_404(Plan, pk=pk, is_active=True)
        employer = EmployerProfile.objects.select_for_update().get(user=request.user)
        for stale in employer.subscriptions.filter(status=Subscription.Status.PENDING):
            if stale.mpesa_payments.filter(status__in=MpesaPayment.OPEN_STATUSES).exists():
                fail("Wait for the M-Pesa prompt on your phone to finish, then try again.")
            stale.status = Subscription.Status.CANCELLED
            stale.save(update_fields=["status"])
        current = current_subscription(employer)
        if current and current.plan_id == plan.pk:
            fail("This plan is already active on your account.")
        subscription = Subscription.objects.create(employer=employer, plan=plan, amount=plan.monthly_price)
        return Response(SubscriptionSerializer(subscription).data, status=status.HTTP_201_CREATED)


class NotificationListView(APIView):
    def get(self, request):
        items = request.user.notifications.all()[:50]
        return Response({"unread": request.user.notifications.filter(is_read=False).count(),
                         "results": NotificationSerializer(items, many=True).data})


class NotificationReadView(APIView):
    def post(self, request, pk):
        notification = get_object_or_404(request.user.notifications, pk=pk)
        notification.is_read = True
        notification.save(update_fields=["is_read"])
        return Response(NotificationSerializer(notification).data)


class NotificationsReadAllView(APIView):
    def post(self, request):
        request.user.notifications.filter(is_read=False).update(is_read=True)
        return Response({"unread": 0})


class ComplaintView(APIView):
    def get(self, request):
        return Response(ComplaintSerializer(request.user.complaints.all(), many=True, context={"request": request}).data)

    def post(self, request):
        if request.user.is_platform_admin:
            fail("Administrators review complaints in the admin portal.")
        serializer = ComplaintSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save(filed_by=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
