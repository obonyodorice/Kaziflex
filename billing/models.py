from django.db import models
from django.utils import timezone


class FeeTier(models.Model):
    """What KaziFlex charges to post a job, based on how many workers it needs.
    The workers' wages are separate and are never part of this fee."""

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
    """A monthly employer subscription."""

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
    """An employer's subscription. For now an administrator activates it by hand once payment is confirmed."""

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
    """One row per published job: what the employer was charged (or why it was free)."""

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
