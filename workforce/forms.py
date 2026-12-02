from django import forms
from django.utils import timezone

from .models import Attendance, Rating, WagePayment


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


class PaymentForm(forms.ModelForm):
    class Meta:
        model = WagePayment
        fields = ["amount", "method", "reference", "note"]

    def __init__(self, *args, balance=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.balance = balance

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if self.balance is not None and amount > self.balance:
            raise forms.ValidationError(f"The balance owed is only KES {self.balance:,.2f}.")
        return amount


class RatingForm(forms.ModelForm):
    score = forms.TypedChoiceField(choices=[(i, f"{i} star{'s' if i > 1 else ''}") for i in range(5, 0, -1)],
                                   coerce=int, widget=forms.RadioSelect)

    class Meta:
        model = Rating
        fields = ["score", "comment"]
