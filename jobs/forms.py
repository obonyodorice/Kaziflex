from django import forms
from django.utils import timezone

from billing.services import fee_tier_for
from core.models import Category

from .models import Complaint, Job


class JobForm(forms.ModelForm):

    class Meta:
        model = Job
        fields = ["title", "category", "description", "image", "location", "workers_required", "pay_amount",
                  "pay_basis", "working_hours", "job_date", "application_deadline", "requirements"]
        widgets = {
            "job_date": forms.DateInput(attrs={"type": "date"}),
            "application_deadline": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 4}),
            "requirements": forms.Textarea(attrs={"rows": 3}),
        }

    def clean(self):
        cleaned = super().clean()
        today = timezone.localdate()
        job_date = cleaned.get("job_date")
        deadline = cleaned.get("application_deadline")
        required = cleaned.get("workers_required")
        is_new = not self.instance.pk

        if is_new and job_date and job_date < today:
            self.add_error("job_date", "The job date cannot be in the past.")
        if is_new and deadline and deadline < today:
            self.add_error("application_deadline", "The deadline cannot be in the past.")
        if deadline and job_date and deadline > job_date:
            self.add_error("application_deadline", "The deadline must be on or before the job date.")

        if required and not is_new:
            if required < self.instance.workers_recruited:
                self.add_error("workers_required",
                               f"You have already accepted {self.instance.workers_recruited} workers, so you cannot go below that.")
            elif self.instance.published_at:
                old_tier, new_tier = fee_tier_for(self.instance.workers_required), fee_tier_for(required)
                if (old_tier and old_tier.pk) != (new_tier and new_tier.pk):
                    self.add_error("workers_required",
                                   "This change moves the job into a different posting-fee band. "
                                   "Please cancel this job and post a new one instead.")
        return cleaned


class ApplyForm(forms.Form):
    note = forms.CharField(
        max_length=300, required=False, label="Short message to the employer (optional)",
        widget=forms.Textarea(attrs={"rows": 2, "placeholder": "e.g. I have 2 years' experience in warehouse work."}),
    )


class JobFilterForm(forms.Form):

    q = forms.CharField(required=False, label="Search",
                        widget=forms.TextInput(attrs={"placeholder": "Search jobs, e.g. cleaner, loader"}))
    location = forms.CharField(required=False,
                               widget=forms.TextInput(attrs={"placeholder": "Location, e.g. Mombasa"}))
    category = forms.ModelChoiceField(queryset=Category.objects.all(), required=False, empty_label="All categories")
    min_pay = forms.DecimalField(required=False, min_value=0, label="Minimum pay (KES)")
    pay_basis = forms.ChoiceField(required=False, choices=[("", "Hourly or daily")] + list(Job.PayBasis.choices))
    date = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}), label="Job date")


class ComplaintForm(forms.ModelForm):
    class Meta:
        model = Complaint
        fields = ["job", "subject", "description"]
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        if user.is_employer:
            jobs = Job.objects.filter(employer=user.employer_profile)
        else:
            jobs = Job.objects.filter(applications__worker=user.worker_profile)
        self.fields["job"].queryset = jobs.distinct()
        self.fields["job"].required = False
        self.fields["job"].empty_label = "Not about a specific job"
