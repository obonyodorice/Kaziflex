import uuid
from datetime import timedelta

from django.db import models
from django.db.models import Q
from django.utils import timezone


class FeeTier(models.Model):
    min_workers = models.PositiveSmallIntegerField()
    max_workers = models.PositiveSmallIntegerField(null=True, blank=True, help_text="Leave empty for 'and above'")
    fee = models.DecimalField("posting fee (KES)", max_digits=8, decimal_places=2)

    class Meta:
        ordering = ["min_workers"]

    def __str__(self):
        upper = f"-{self.max_workers}" if self.max_workers else "+"
        return f"{self.min_workers}{upper} workers: KES {self.fee:,.0f}"

    @property
    def label(self):
        if self.max_workers is None:
            return f"{self.min_workers}+ workers"
        if self.max_workers == self.min_workers:
            return f"{self.min_workers} worker" + ("s" if self.min_workers > 1 else "")
        return f"{self.min_workers}-{self.max_workers} workers"


class Plan(models.Model):
    name = models.CharField(max_length=60)
    monthly_price = models.DecimalField("price per month (KES)", max_digits=8, decimal_places=2)
    included_jobs = models.PositiveSmallIntegerField(
        null=True, blank=True, help_text="Job postings covered per month. Leave empty for unlimited."
    )
    features = models.TextField(blank=True, help_text="One feature per line")
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "monthly_price"]

    def __str__(self):
        return self.name

    @property
    def feature_list(self):
        return [line.strip() for line in self.features.splitlines() if line.strip()]


class Subscription(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Waiting for payment"
        ACTIVE = "active", "Active"
        EXPIRED = "expired", "Expired"
        CANCELLED = "cancelled", "Cancelled"

    employer = models.ForeignKey("accounts.EmployerProfile", on_delete=models.CASCADE, related_name="subscriptions")
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="subscriptions")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    amount = models.DecimalField(max_digits=8, decimal_places=2, default=0, help_text="Amount received (KES)")
    started_on = models.DateField(null=True, blank=True)
    expires_on = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.employer} - {self.plan}"

    @property
    def is_current(self):
        return self.status == self.Status.ACTIVE and self.expires_on is not None and self.expires_on >= timezone.localdate()


class PostingFee(models.Model):
    class Reason(models.TextChoices):
        INTRO_FREE = "intro_free", "Free introductory posting"
        PLAN_INCLUDED = "plan_included", "Covered by subscription"
        STANDARD = "standard", "Standard posting fee"

    class Status(models.TextChoices):
        WAIVED = "waived", "No charge"
        DUE = "due", "Payment due"
        PAID = "paid", "Paid"

    job = models.OneToOneField("jobs.Job", on_delete=models.CASCADE, related_name="posting_fee")
    employer = models.ForeignKey("accounts.EmployerProfile", on_delete=models.CASCADE, related_name="posting_fees")
    workers_required = models.PositiveSmallIntegerField()
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    reason = models.CharField(max_length=15, choices=Reason.choices)
    status = models.CharField(max_length=10, choices=Status.choices)
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.job} - KES {self.amount}"


class MpesaPayment(models.Model):
    class Status(models.TextChoices):
        STARTING = "starting", "Waiting for M-Pesa"
        PENDING = "pending", "Waiting for confirmation"
        SUCCEEDED = "succeeded", "Paid"
        FAILED = "failed", "Payment failed"
        SUPERSEDED = "superseded", "Replaced sandbox attempt"

    class Payout(models.TextChoices):
        NONE = "", "Not a wage payment"
        SENDING = "sending", "Sending to worker"
        PAID = "paid", "Sent to worker"
        FAILED = "failed", "Could not reach worker"

    OPEN_STATUSES = (Status.STARTING, Status.PENDING)
    PAYOUT_TIMEOUT = timedelta(minutes=3)
    TIMEOUT_MESSAGE = "M-Pesa did not confirm the transfer. Check the worker's phone before sending again."

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    callback_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    job = models.ForeignKey("jobs.Job", on_delete=models.PROTECT, related_name="mpesa_payments", null=True, blank=True)
    subscription = models.ForeignKey(Subscription, on_delete=models.PROTECT, related_name="mpesa_payments", null=True, blank=True)
    application = models.ForeignKey("jobs.Application", on_delete=models.PROTECT, related_name="mpesa_payments", null=True, blank=True)
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    phone = models.CharField(max_length=12)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.STARTING)
    checkout_id = models.CharField(max_length=100, unique=True, null=True, blank=True)
    merchant_id = models.CharField(max_length=100, blank=True)
    receipt = models.CharField(max_length=40, blank=True)
    message = models.CharField(max_length=255, blank=True)
    payout_status = models.CharField(max_length=10, choices=Payout.choices, default=Payout.NONE, blank=True)
    payout_receipt = models.CharField(max_length=40, blank=True)
    payout_message = models.CharField(max_length=255, blank=True)
    payout_started_at = models.DateTimeField(null=True, blank=True)
    checked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["job"], condition=Q(status__in=("starting", "pending", "succeeded")), name="mpesa_payment_per_job",
            ),
            models.UniqueConstraint(
                fields=["subscription"], condition=Q(status__in=("starting", "pending", "succeeded")),
                name="mpesa_payment_per_subscription",
            ),
            models.UniqueConstraint(
                fields=["application"], condition=Q(status__in=("starting", "pending")), name="mpesa_open_payment_per_application",
            ),
        ]

    def __str__(self):
        return f"M-Pesa payment {self.pk}"

    @property
    def payout_timed_out(self):
        started = self.payout_started_at or self.created_at
        return self.payout_status == self.Payout.SENDING and timezone.now() > started + self.PAYOUT_TIMEOUT

    @property
    def payout_state(self):
        """The payout status to show: a transfer M-Pesa never confirmed counts as failed."""
        return self.Payout.FAILED if self.payout_timed_out else self.payout_status

    @property
    def is_sending(self):
        """Wages collected from the employer and still on their way to the worker."""
        return self.status == self.Status.SUCCEEDED and self.payout_state == self.Payout.SENDING

    @property
    def outcome(self):
        """One simple answer for every screen: pending, successful or failed."""
        if self.status in self.OPEN_STATUSES:
            return "pending"
        if self.status != self.Status.SUCCEEDED:
            return "failed"
        if not self.application_id:
            return "successful"
        return {self.Payout.PAID: "successful", self.Payout.FAILED: "failed"}.get(self.payout_state, "pending")
