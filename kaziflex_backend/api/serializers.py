from django.forms.models import model_to_dict
from rest_framework import serializers

from accounts.forms import EmployerRegisterForm, WorkerRegisterForm
from accounts.models import EmployerProfile, Notification, User, WorkerProfile
from accounts.verification import tell_admins_about_new_id
from billing.models import FeeTier, MpesaPayment, Plan, PostingFee, Subscription
from billing.payments import retry_available
from core.models import Category, Testimonial
from jobs.forms import JobForm
from jobs.models import Application, Complaint, Job
from workforce.forms import AttendanceForm
from workforce.models import Attendance, Rating, WagePayment
from workforce.services import application_money, attendance_state, job_payment_summary, payment_state


def form_errors(form):
    return {("non_field_errors" if key == "__all__" else key): [str(e) for e in errors] for key, errors in form.errors.items()}


class CategorySerializer(serializers.ModelSerializer):
    image_url = serializers.ReadOnlyField()
    open_jobs = serializers.IntegerField(read_only=True)

    class Meta:
        model = Category
        fields = ["id", "name", "slug", "icon", "image_url", "open_jobs"]


class EmployerMiniSerializer(serializers.ModelSerializer):
    business_name = serializers.CharField(source="display_name", read_only=True)
    is_verified = serializers.BooleanField(source="user.is_verified", read_only=True)
    average_rating = serializers.ReadOnlyField()
    logo = serializers.ImageField(read_only=True)

    class Meta:
        model = EmployerProfile
        fields = ["id", "business_name", "location", "description", "logo", "is_verified", "average_rating"]


class WorkerCardSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="user.display_name", read_only=True)
    is_verified = serializers.BooleanField(source="user.is_verified", read_only=True)
    skills = CategorySerializer(many=True, read_only=True)
    average_rating = serializers.ReadOnlyField()
    jobs_completed = serializers.ReadOnlyField()
    photo = serializers.ImageField(read_only=True)
    phone = serializers.SerializerMethodField()
    rating_count = serializers.SerializerMethodField()

    class Meta:
        model = WorkerProfile
        fields = ["id", "name", "location", "bio", "experience_years", "skills", "photo", "is_available",
                  "is_verified", "average_rating", "rating_count", "jobs_completed", "phone"]

    def get_rating_count(self, worker):
        return Rating.objects.filter(application__worker=worker, given_by="employer").count()

    def get_phone(self, worker):
        return worker.user.phone if self.context.get("show_phone") else None


class IdVerificationSerializer(serializers.ModelSerializer):
    """National ID upload and checks, the same for workers and employers."""

    id_photo = serializers.ImageField(write_only=True, required=False)
    has_id_photo = serializers.SerializerMethodField()
    is_verified = serializers.BooleanField(source="user.is_verified", read_only=True)

    def get_has_id_photo(self, profile):
        return bool(profile.id_photo)

    def validate_id_number(self, value):
        value = value.strip()
        if not value:
            return value
        if not (value.isdigit() and 7 <= len(value) <= 9):
            raise serializers.ValidationError("Enter your National ID number using digits only (7 to 9 digits).")
        if self.Meta.model.objects.filter(id_number=value).exclude(pk=getattr(self.instance, "pk", None)).exists():
            raise serializers.ValidationError("This ID number is already used on another account.")
        return value

    def validate_id_photo(self, photo):
        if photo.size > 5 * 1024 * 1024:
            raise serializers.ValidationError("The photo is too big. Please upload one under 5 MB.")
        return photo

    def validate(self, attrs):
        changing_id = "id_photo" in attrs or ("id_number" in attrs and self.instance is not None and attrs["id_number"] != self.instance.id_number)
        if self.instance is not None and self.instance.user.is_verified and changing_id:
            raise serializers.ValidationError({"id_number": "Your account is already verified, so your ID cannot be changed."})
        if "id_photo" in attrs:
            number = attrs.get("id_number") or (self.instance.id_number if self.instance else "")
            if not number:
                raise serializers.ValidationError({"id_number": "Enter your ID number together with the photo."})
        return attrs

    def update(self, instance, validated_data):
        sent_new_id = "id_photo" in validated_data
        if sent_new_id:
            validated_data.update(id_status=WorkerProfile.IdStatus.PENDING, id_note="")
        instance = super().update(instance, validated_data)
        if sent_new_id:
            tell_admins_about_new_id(instance)
        return instance


class WorkerProfileSerializer(IdVerificationSerializer):
    full_name = serializers.CharField(source="user.first_name", max_length=100)
    skills = serializers.PrimaryKeyRelatedField(many=True, queryset=Category.objects.all(), required=False)
    skills_detail = CategorySerializer(source="skills", many=True, read_only=True)
    average_rating = serializers.ReadOnlyField()
    jobs_completed = serializers.ReadOnlyField()

    class Meta:
        model = WorkerProfile
        fields = ["id", "full_name", "photo", "location", "experience_years", "skills", "skills_detail", "bio",
                  "id_number", "id_photo", "has_id_photo", "id_status", "id_note", "is_verified", "is_available",
                  "average_rating", "jobs_completed"]
        read_only_fields = ["id_status", "id_note"]

    def update(self, instance, validated_data):
        user_data = validated_data.pop("user", {})
        if "first_name" in user_data:
            instance.user.first_name = user_data["first_name"]
            instance.user.save(update_fields=["first_name"])
        return super().update(instance, validated_data)


class EmployerProfileSerializer(IdVerificationSerializer):
    average_rating = serializers.ReadOnlyField()

    class Meta:
        model = EmployerProfile
        fields = ["id", "employer_type", "business_name", "logo", "location", "description", "average_rating",
                  "id_number", "id_photo", "has_id_photo", "id_status", "id_note", "is_verified"]
        read_only_fields = ["id_status", "id_note"]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        kind = attrs.get("employer_type", self.instance.employer_type)
        if kind == EmployerProfile.Type.BUSINESS and not attrs.get("business_name", self.instance.business_name):
            raise serializers.ValidationError({"business_name": "Enter your business name."})
        return attrs


class UserSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="display_name", read_only=True)
    profile = serializers.SerializerMethodField()
    unread_notifications = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "phone", "name", "role", "is_verified", "profile", "unread_notifications"]

    def get_profile(self, user):
        if user.is_worker and hasattr(user, "worker_profile"):
            return WorkerProfileSerializer(user.worker_profile, context=self.context).data
        if user.is_employer and hasattr(user, "employer_profile"):
            return EmployerProfileSerializer(user.employer_profile, context=self.context).data
        return None

    def get_unread_notifications(self, user):
        return user.notifications.filter(is_read=False).count()


class RegisterSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=100)
    phone = serializers.CharField(max_length=20)
    location = serializers.CharField(max_length=100)
    business_name = serializers.CharField(max_length=120, required=False, allow_blank=True)
    employer_type = serializers.CharField(required=False, allow_blank=True)
    password = serializers.CharField(write_only=True)
    password2 = serializers.CharField(write_only=True)

    def validate(self, attrs):
        form_class = EmployerRegisterForm if self.context["role"] == User.Role.EMPLOYER else WorkerRegisterForm
        form = form_class({
            "full_name": attrs["full_name"], "phone": attrs["phone"], "location": attrs["location"],
            "business_name": attrs.get("business_name", ""), "employer_type": attrs.get("employer_type", ""),
            "password1": attrs["password"], "password2": attrs["password2"],
        })
        if not form.is_valid():
            raise serializers.ValidationError(form_errors(form))
        attrs["_form"] = form
        return attrs

    def create(self, validated_data):
        return validated_data["_form"].save(self.context["role"])


class LoginSerializer(serializers.Serializer):
    phone = serializers.CharField()
    password = serializers.CharField(write_only=True)


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "title", "body", "link", "is_read", "created_at"]


class JobSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    employer = EmployerMiniSerializer(read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    pay_display = serializers.ReadOnlyField()
    work_days_display = serializers.CharField(source="get_work_days_display", read_only=True)
    pay_schedule_display = serializers.CharField(source="get_pay_schedule_display", read_only=True)
    pay_basis_display = serializers.CharField(source="get_pay_basis_display", read_only=True)
    moderation_display = serializers.CharField(source="get_moderation_display", read_only=True)
    status_style = serializers.ReadOnlyField()
    positions_remaining = serializers.ReadOnlyField()
    fill_percent = serializers.ReadOnlyField()
    image_url = serializers.ReadOnlyField()
    is_open_for_applications = serializers.ReadOnlyField()
    my_status = serializers.CharField(read_only=True)
    applicant_count = serializers.IntegerField(read_only=True)
    new_count = serializers.IntegerField(read_only=True)
    payment_summary = serializers.SerializerMethodField()

    def get_payment_summary(self, job):
        """Only the employer who owns the job (and admins) see how far its wages are paid."""
        request = self.context.get("request")
        user = request.user if request else None
        if user and user.is_authenticated and (user.is_platform_admin or job.employer.user_id == user.id):
            return job_payment_summary(job)
        return None

    class Meta:
        model = Job
        fields = ["id", "title", "description", "category", "employer", "location", "pay_amount", "pay_basis",
                  "pay_basis_display", "pay_display", "working_hours", "job_date", "application_deadline",
                  "workers_required", "workers_recruited", "positions_remaining", "fill_percent", "status",
                  "status_display", "status_style", "recruitment_closed", "moderation", "moderation_display",
                  "image_url", "is_open_for_applications", "is_editable", "published_at", "my_status",
                  "applicant_count", "new_count", "payment_summary", "end_date", "pay_schedule", "pay_schedule_display", "work_days", "work_days_display"]


class JobDetailSerializer(JobSerializer):
    image = serializers.ImageField(read_only=True)
    admin_note = serializers.SerializerMethodField()
    my_application = serializers.SerializerMethodField()
    can_apply = serializers.SerializerMethodField()
    is_owner = serializers.SerializerMethodField()

    class Meta(JobSerializer.Meta):
        fields = JobSerializer.Meta.fields + ["requirements", "created_at", "image", "admin_note", "my_application",
                                              "can_apply", "is_owner"]

    def get_admin_note(self, job):
        return job.admin_note if self.get_is_owner(job) else ""

    def _user(self):
        request = self.context.get("request")
        return request.user if request else None

    def _application(self, job):
        user = self._user()
        if user and user.is_authenticated and user.is_worker and hasattr(user, "worker_profile"):
            return Application.objects.filter(job=job, worker=user.worker_profile).first()
        return None

    def get_my_application(self, job):
        application = self._application(job)
        if not application:
            return None
        return {"id": application.id, "status": application.status, "status_display": application.get_status_display(),
                "status_style": application.status_style, "can_withdraw": application.can_withdraw}

    def get_can_apply(self, job):
        user = self._user()
        return bool(user and user.is_authenticated and user.is_worker
                    and self._application(job) is None and job.is_open_for_applications)

    def get_is_owner(self, job):
        user = self._user()
        return bool(user and user.is_authenticated and user.is_employer and job.employer.user_id == user.id)


class JobWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Job
        fields = ["title", "category", "description", "image", "location", "workers_required", "pay_amount",
                  "pay_basis", "working_hours", "job_date", "application_deadline", "requirements", "end_date", "pay_schedule", "work_days"]

    def validate(self, attrs):
        data = {}
        if self.instance is not None:
            data.update(model_to_dict(self.instance, fields=list(JobForm.Meta.fields)))
            data.pop("image", None)
        for key, value in attrs.items():
            if key != "image":
                data[key] = value.pk if hasattr(value, "pk") else value
        request = self.context["request"]
        form = JobForm(data, request.FILES or None, instance=self.instance)
        if not form.is_valid():
            raise serializers.ValidationError(form_errors(form))
        return attrs


class ApplicationSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    status_style = serializers.ReadOnlyField()
    can_withdraw = serializers.BooleanField(read_only=True)
    job = JobSerializer(read_only=True)
    worker = WorkerCardSerializer(read_only=True)
    money = serializers.SerializerMethodField()
    rated_by_me = serializers.SerializerMethodField()
    attendance = serializers.SerializerMethodField()
    payments = serializers.SerializerMethodField()
    attendance_status = serializers.SerializerMethodField()
    pay_status = serializers.SerializerMethodField()
    last_payment = serializers.SerializerMethodField()

    class Meta:
        model = Application
        fields = ["id", "status", "status_display", "status_style", "note", "applied_at", "decided_at", "can_withdraw",
                  "job", "worker", "money", "rated_by_me", "attendance", "payments", "attendance_status", "pay_status",
                  "last_payment"]

    def _accepted(self, application):
        return application.status == Application.Status.ACCEPTED

    def get_attendance_status(self, application):
        return attendance_state(application) if self._accepted(application) else None

    def _is_employer(self):
        request = self.context.get("request")
        return bool(request and request.user.is_authenticated and request.user.is_employer)

    def get_pay_status(self, application):
        if not self._accepted(application):
            return None
        state = payment_state(application, application_money(application))
        # A worker only needs to know they are not paid yet; the failed transfer is the employer's to retry.
        return "pending" if state == "failed" and not self._is_employer() else state

    def get_last_payment(self, application):
        payment = next(iter(application.mpesa_payments.all()), None) if self._accepted(application) and self._is_employer() else None
        return MpesaPaymentSerializer(payment).data if payment else None

    def get_payments(self, application):
        if not self.context.get("with_payments"):
            return None
        return PaymentSerializer(list(application.payments.all()), many=True).data

    def get_money(self, application):
        if application.status != Application.Status.ACCEPTED:
            return None
        return {key: float(value) for key, value in application_money(application).items()}

    def get_rated_by_me(self, application):
        request = self.context.get("request")
        role = request.user.role if request else None
        return any(r.given_by == role for r in application.ratings.all())

    def get_attendance(self, application):
        if not self.context.get("with_attendance"):
            return None
        return AttendanceSerializer(application.attendance_records.all(), many=True).data


class AttendanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attendance
        fields = ["id", "date", "present", "hours"]


class AttendanceWriteSerializer(serializers.Serializer):
    date = serializers.DateField()
    present = serializers.BooleanField(default=True)
    hours = serializers.DecimalField(max_digits=4, decimal_places=1, required=False, allow_null=True)

    def validate(self, attrs):
        form = AttendanceForm({"date": attrs["date"], "present": attrs.get("present", True), "hours": attrs.get("hours")},
                              application=self.context["application"])
        if not form.is_valid():
            raise serializers.ValidationError(form_errors(form))
        return attrs


class MpesaPaymentSerializer(serializers.ModelSerializer):
    """One M-Pesa transaction. `outcome` is always pending, successful or failed."""
    receipt = serializers.SerializerMethodField()
    payout_status = serializers.CharField(source="payout_state", read_only=True)
    payout_message = serializers.SerializerMethodField()
    outcome = serializers.ReadOnlyField()
    retry_available = serializers.SerializerMethodField()

    class Meta:
        model = MpesaPayment
        fields = ["id", "amount", "status", "outcome", "message", "receipt", "retry_available",
                  "payout_status", "payout_receipt", "payout_message", "created_at"]

    def get_receipt(self, payment):
        return payment.receipt if payment.status == MpesaPayment.Status.SUCCEEDED else ""

    def get_payout_message(self, payment):
        return payment.payout_message or (MpesaPayment.TIMEOUT_MESSAGE if payment.payout_timed_out else "")

    def get_retry_available(self, payment):
        return retry_available(payment)


class PaymentSerializer(serializers.ModelSerializer):
    method_display = serializers.CharField(source="get_method_display", read_only=True)

    class Meta:
        model = WagePayment
        fields = ["id", "amount", "method", "method_display", "reference", "note", "paid_at"]
        read_only_fields = ["paid_at"]

    def validate_method(self, method):
        if method == WagePayment.Method.MPESA:
            raise serializers.ValidationError("M-Pesa wages are paid with the Pay with M-Pesa button.")
        return method

    def validate_amount(self, amount):
        balance = self.context.get("balance")
        if balance is not None and amount > balance:
            raise serializers.ValidationError(f"The balance owed is only KES {balance:,.2f}.")
        return amount


class RatingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Rating
        fields = ["id", "score", "comment", "created_at"]
        read_only_fields = ["created_at"]


class ReviewSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(source="application.job.title", read_only=True)
    business_name = serializers.CharField(source="application.job.employer.display_name", read_only=True)

    class Meta:
        model = Rating
        fields = ["id", "score", "comment", "created_at", "job_title", "business_name"]


class FeeTierSerializer(serializers.ModelSerializer):
    class Meta:
        model = FeeTier
        fields = ["id", "label", "min_workers", "max_workers", "fee"]


class PlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = Plan
        fields = ["id", "name", "monthly_price", "included_jobs", "feature_list"]


class SubscriptionSerializer(serializers.ModelSerializer):
    plan = PlanSerializer(read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    is_current = serializers.ReadOnlyField()

    class Meta:
        model = Subscription
        fields = ["id", "plan", "status", "status_display", "amount", "started_on", "expires_on", "is_current"]


class PostingFeeSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(source="job.title", read_only=True)
    reason_display = serializers.CharField(source="get_reason_display", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = PostingFee
        fields = ["id", "job", "job_title", "workers_required", "amount", "reason", "reason_display", "status",
                  "status_display", "created_at"]


class TestimonialSerializer(serializers.ModelSerializer):
    photo = serializers.ImageField(read_only=True)

    class Meta:
        model = Testimonial
        fields = ["id", "name", "description", "quote", "photo"]


class ComplaintSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Complaint
        fields = ["id", "job", "subject", "description", "status", "status_display", "created_at"]
        read_only_fields = ["status", "created_at"]

    def validate_job(self, job):
        user = self.context["request"].user
        if job is None:
            return job
        if user.is_employer:
            allowed = Job.objects.filter(employer=user.employer_profile, pk=job.pk).exists()
        else:
            allowed = Job.objects.filter(applications__worker=user.worker_profile, pk=job.pk).exists()
        if not allowed:
            raise serializers.ValidationError("You can only report a problem about a job you are part of.")
        return job


class AdminUserSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="display_name", read_only=True)
    role_display = serializers.CharField(source="get_role_display", read_only=True)
    business_name = serializers.SerializerMethodField()
    location = serializers.SerializerMethodField()
    worker_profile_id = serializers.SerializerMethodField()
    id_number = serializers.SerializerMethodField()
    id_status = serializers.SerializerMethodField()
    id_note = serializers.SerializerMethodField()
    has_id_photo = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "phone", "name", "role", "role_display", "is_verified", "is_active", "date_joined",
                  "business_name", "location", "worker_profile_id", "id_number", "id_status", "id_note", "has_id_photo"]

    def _profile(self, user):
        """The worker or employer profile, which holds the ID details."""
        if user.is_worker:
            return getattr(user, "worker_profile", None)
        return getattr(user, "employer_profile", None) if user.is_employer else None

    def get_id_number(self, user):
        profile = self._profile(user)
        return profile.id_number if profile else None

    def get_id_status(self, user):
        profile = self._profile(user)
        return profile.id_status if profile else None

    def get_id_note(self, user):
        profile = self._profile(user)
        return profile.id_note if profile else None

    def get_has_id_photo(self, user):
        profile = self._profile(user)
        return bool(profile and profile.id_photo)

    def get_worker_profile_id(self, user):
        return user.worker_profile.pk if user.is_worker and hasattr(user, "worker_profile") else None

    def get_business_name(self, user):
        return user.employer_profile.business_name if user.is_employer and hasattr(user, "employer_profile") else None

    def get_location(self, user):
        if user.is_employer and hasattr(user, "employer_profile"):
            return user.employer_profile.location
        if user.is_worker and hasattr(user, "worker_profile"):
            return user.worker_profile.location
        return None


class AdminJobSerializer(JobSerializer):
    class Meta(JobSerializer.Meta):
        fields = JobSerializer.Meta.fields + ["admin_note", "created_at"]


class AdminSubscriptionSerializer(SubscriptionSerializer):
    employer = EmployerMiniSerializer(read_only=True)
    employer_phone = serializers.CharField(source="employer.user.phone", read_only=True)

    class Meta(SubscriptionSerializer.Meta):
        fields = SubscriptionSerializer.Meta.fields + ["employer", "employer_phone", "created_at"]


class AdminComplaintSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    filed_by = serializers.SerializerMethodField()
    job_title = serializers.CharField(source="job.title", read_only=True, default=None)

    class Meta:
        model = Complaint
        fields = ["id", "subject", "description", "status", "status_display", "admin_notes", "filed_by", "job",
                  "job_title", "created_at", "resolved_at"]

    def get_filed_by(self, complaint):
        user = complaint.filed_by
        return {"id": user.id, "name": user.display_name, "phone": user.phone, "role": user.role,
                "role_display": user.get_role_display()}
