from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class JobQuerySet(models.QuerySet):
    def visible(self):
        return self.filter(
            moderation=Job.Moderation.APPROVED,
            published_at__isnull=False,
            status__in=Job.RECRUITING_STATUSES,
            job_date__gte=timezone.localdate(),
        )


class Job(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        OPEN = "open", "Open"
        ALMOST_FULL = "almost_full", "Almost Full"
        FULL = "full", "Full"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    class PayBasis(models.TextChoices):
        HOURLY = "hourly", "per hour"
        DAILY = "daily", "per day"
        WEEKLY = "weekly", "per week"

    class PaySchedule(models.TextChoices):
        DAILY = "daily", "Every day"
        WEEKLY = "weekly", "Every week"
        END = "end", "At the end of the job"

    class WorkDays(models.IntegerChoices):
        WEEKDAYS = 5, "Monday to Friday"
        SIX = 6, "Monday to Saturday"
        ALL = 7, "Every day"

    class Moderation(models.TextChoices):
        APPROVED = "approved", "Approved"
        FLAGGED = "flagged", "Flagged for review"
        REMOVED = "removed", "Removed by admin"

    RECRUITING_STATUSES = (Status.OPEN, Status.ALMOST_FULL, Status.FULL)
    ACTIVE_STATUSES = (Status.OPEN, Status.ALMOST_FULL, Status.FULL, Status.IN_PROGRESS)
    STATUS_STYLES = {
        "draft": "secondary", "open": "success", "almost_full": "warning", "full": "danger",
        "in_progress": "primary", "completed": "dark", "cancelled": "secondary",
    }

    employer = models.ForeignKey("accounts.EmployerProfile", on_delete=models.CASCADE, related_name="jobs")
    category = models.ForeignKey("core.Category", on_delete=models.PROTECT, related_name="jobs")
    title = models.CharField(max_length=120, help_text="e.g. Warehouse Assistants")
    description = models.TextField()
    image = models.ImageField(upload_to="jobs/", blank=True, help_text="A photo of the work. Leave empty to use the category photo.")
    location = models.CharField(max_length=120, help_text="e.g. Nyali, Mombasa")

    workers_required = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(200)])
    workers_recruited = models.PositiveSmallIntegerField(default=0, editable=False)

    pay_amount = models.DecimalField("pay (KES)", max_digits=8, decimal_places=2, validators=[MinValueValidator(1)])
    pay_basis = models.CharField(max_length=10, choices=PayBasis.choices, default=PayBasis.DAILY)
    working_hours = models.CharField(max_length=80, help_text="e.g. 8:00 AM - 5:00 PM")
    job_date = models.DateField()
    application_deadline = models.DateField()
    end_date = models.DateField("last work day", null=True, blank=True, help_text="Leave empty for a one-day job")
    work_days = models.PositiveSmallIntegerField("working days", choices=WorkDays.choices, default=WorkDays.ALL,
                                                 help_text="A weekly rate is split across these days")
    pay_schedule = models.CharField("when workers are paid", max_length=10, choices=PaySchedule.choices, blank=True)
    requirements = models.TextField("skills or requirements", blank=True)

    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    recruitment_closed = models.BooleanField(default=False, help_text="Employer stopped taking applications")
    moderation = models.CharField(max_length=10, choices=Moderation.choices, default=Moderation.APPROVED)
    admin_note = models.CharField(max_length=200, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(null=True, blank=True)

    objects = JobQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.employer})"

    def clean(self):
        if self.job_date and self.application_deadline and self.application_deadline > self.job_date:
            raise ValidationError({"application_deadline": "The deadline must be on or before the job date."})
        if self.job_date and self.end_date and self.end_date < self.job_date:
            raise ValidationError({"end_date": "The last work day cannot be before the job date."})

    def get_absolute_url(self):
        return f"/jobs/{self.pk}/"

    @property
    def positions_remaining(self):
        return max(self.workers_required - self.workers_recruited, 0)

    @property
    def fill_percent(self):
        return int(self.workers_recruited * 100 / self.workers_required) if self.workers_required else 0

    @property
    def status_style(self):
        return self.STATUS_STYLES.get(self.status, "secondary")

    @property
    def pay_display(self):
        return f"KES {self.pay_amount:,.0f} {self.get_pay_basis_display()}"

    @property
    def image_url(self):
        return self.image.url if self.image else self.category.image_url

    @property
    def is_editable(self):
        return self.status in (self.Status.DRAFT, *self.RECRUITING_STATUSES)

    @property
    def is_open_for_applications(self):
        return (
            self.published_at is not None
            and self.moderation == self.Moderation.APPROVED
            and self.status in (self.Status.OPEN, self.Status.ALMOST_FULL)
            and not self.recruitment_closed
            and self.application_deadline >= timezone.localdate()
        )


class Application(models.Model):
    class Status(models.TextChoices):
        APPLIED = "applied", "Applied"
        SHORTLISTED = "shortlisted", "Shortlisted"
        ACCEPTED = "accepted", "Accepted"
        REJECTED = "rejected", "Not selected"
        WITHDRAWN = "withdrawn", "Withdrawn"

    STATUS_STYLES = {"applied": "secondary", "shortlisted": "info", "accepted": "success",
                     "rejected": "danger", "withdrawn": "dark"}

    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="applications")
    worker = models.ForeignKey("accounts.WorkerProfile", on_delete=models.CASCADE, related_name="applications")
    note = models.CharField("message to the employer", max_length=300, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.APPLIED)
    applied_at = models.DateTimeField(auto_now_add=True)
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-applied_at"]
        constraints = [models.UniqueConstraint(fields=["job", "worker"], name="one_application_per_worker_per_job")]

    def __str__(self):
        return f"{self.worker} -> {self.job.title}"

    @property
    def status_style(self):
        return self.STATUS_STYLES.get(self.status, "secondary")

    @property
    def can_withdraw(self):
        return (self.status in (self.Status.APPLIED, self.Status.SHORTLISTED, self.Status.ACCEPTED)
                and self.job.status in Job.RECRUITING_STATUSES)


class Complaint(models.Model):
    class Status(models.TextChoices):
        OPEN = "open", "Open"
        INVESTIGATING = "investigating", "Investigating"
        RESOLVED = "resolved", "Resolved"
        DISMISSED = "dismissed", "Dismissed"

    filed_by = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="complaints")
    job = models.ForeignKey(Job, on_delete=models.SET_NULL, null=True, blank=True, related_name="complaints")
    subject = models.CharField(max_length=120)
    description = models.TextField()
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.OPEN)
    admin_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.subject
