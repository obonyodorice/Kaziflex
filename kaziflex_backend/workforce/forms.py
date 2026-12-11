from django import forms
from django.utils import timezone

from .models import Attendance


class AttendanceForm(forms.ModelForm):
    class Meta:
        model = Attendance
        fields = ["date", "present", "hours"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, application=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.application = application

    def clean(self):
        cleaned = super().clean()
        day = cleaned.get("date")
        if day and day > timezone.localdate():
            self.add_error("date", "You cannot mark attendance for a future date.")
        if day and self.application and day < self.application.job.job_date:
            self.add_error("date", "This is before the job date.")
        if cleaned.get("present") and self.application and self.application.job.pay_basis == "hourly" and not cleaned.get("hours"):
            self.add_error("hours", "Enter the hours worked. This job is paid per hour.")
        return cleaned
