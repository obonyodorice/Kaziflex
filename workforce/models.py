from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class Attendance(models.Model):

    application = models.ForeignKey("jobs.Application", on_delete=models.CASCADE, related_name="attendance_records")
    date = models.DateField(default=timezone.localdate)
    present = models.BooleanField(default=True)
    hours = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True,
                                help_text="Hours worked (needed for jobs paid per hour)")

    class Meta:
        ordering = ["-date"]
        constraints = [models.UniqueConstraint(fields=["application", "date"], name="one_attendance_per_day")]

    def __str__(self):
        return f"{self.application.worker} on {self.date}"


class WagePayment(models.Model):
    class Method(models.TextChoices):
        CASH = "cash", "Cash"
        MPESA = "mpesa", "M-Pesa"
        OTHER = "other", "Other"

    application = models.ForeignKey("jobs.Application", on_delete=models.CASCADE, related_name="payments")
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(1)])
    method = models.CharField(max_length=10, choices=Method.choices, default=Method.CASH)
    reference = models.CharField("M-Pesa code or reference", max_length=40, blank=True)
    note = models.CharField(max_length=200, blank=True)
    paid_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-paid_at"]

    def __str__(self):
        return f"KES {self.amount} to {self.application.worker}"


class Rating(models.Model):

    class GivenBy(models.TextChoices):
        EMPLOYER = "employer", "Employer"
        WORKER = "worker", "Worker"

    application = models.ForeignKey("jobs.Application", on_delete=models.CASCADE, related_name="ratings")
    given_by = models.CharField(max_length=10, choices=GivenBy.choices)
    score = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["application", "given_by"], name="one_rating_per_side")]

    def __str__(self):
        return f"{self.score}/5 ({self.given_by})"
