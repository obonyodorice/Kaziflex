from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Avg


class User(AbstractUser):
    """One user table for everybody. `role` decides which portal they see.

    Workers and employers log in with their phone number (we store it as the username too).
    """

    class Role(models.TextChoices):
        WORKER = "worker", "Worker"
        EMPLOYER = "employer", "Employer"
        ADMIN = "admin", "Administrator"

    role = models.CharField(max_length=10, choices=Role.choices, default=Role.WORKER)
    phone = models.CharField(
        max_length=10,
        unique=True,
        validators=[RegexValidator(r"^0[17]\d{8}$", "Enter a Kenyan mobile number, e.g. 0712345678.")],
    )
    is_verified = models.BooleanField(default=False, help_text="Checked by a KaziFlex administrator")

    REQUIRED_FIELDS = ["phone"]   # asked for by `createsuperuser`

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Role.ADMIN
        super().save(*args, **kwargs)

    @property
    def is_worker(self):
        return self.role == self.Role.WORKER

    @property
    def is_employer(self):
        return self.role == self.Role.EMPLOYER

    @property
    def is_platform_admin(self):
        return self.role == self.Role.ADMIN or self.is_superuser

    @property
    def display_name(self):
        return self.first_name or self.username


class WorkerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="worker_profile")
    location = models.CharField(max_length=100, help_text="Town or area, e.g. Likoni, Mombasa")
    bio = models.TextField(blank=True, help_text="A few words about your work experience")
    experience_years = models.PositiveSmallIntegerField(default=0)
    skills = models.ManyToManyField("core.Category", blank=True, related_name="skilled_workers")
    photo = models.ImageField(upload_to="workers/", blank=True)
    id_number = models.CharField("National ID number", max_length=20, blank=True)
    is_available = models.BooleanField(default=True, help_text="Show me as available for work")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user.display_name

    @property
    def average_rating(self):
        """Average of the scores employers gave this worker (None if nobody has rated yet)."""
        result = self.applications.filter(ratings__given_by="employer").aggregate(avg=Avg("ratings__score"))
        return result["avg"]

    @property
    def jobs_completed(self):
        return self.applications.filter(status="accepted", job__status="completed").count()


class EmployerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="employer_profile")
    business_name = models.CharField(max_length=120)
    location = models.CharField(max_length=100, help_text="Town or area, e.g. Industrial Area, Nairobi")
    description = models.TextField(blank=True, help_text="What does your business do?")
    logo = models.ImageField(upload_to="employers/", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.business_name

    @property
    def average_rating(self):
        """Average of the scores workers gave this employer."""
        from workforce.models import Rating   # imported here to avoid a circular import

        result = Rating.objects.filter(application__job__employer=self, given_by="worker").aggregate(avg=Avg("score"))
        return result["avg"]


class Notification(models.Model):
    """A short message shown in the bell menu, e.g. 'You have been selected for Warehouse Assistants'."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=120)
    body = models.CharField(max_length=255, blank=True)
    link = models.CharField(max_length=200, blank=True, help_text="Page to open when the notification is clicked")
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user}: {self.title}"
