from django import forms
from django.contrib.auth.password_validation import validate_password
from django.db import transaction

from .models import EmployerProfile, User, WorkerProfile
from .utils import PHONE_PATTERN, looks_like_phone, normalize_phone



class WorkerRegisterForm(forms.Form):
    full_name = forms.CharField(max_length=100)
    phone = forms.CharField(max_length=20, label="Phone number", widget=forms.TextInput(attrs={"inputmode": "tel"}))
    location = forms.CharField(max_length=100, label="Where do you live?", help_text="Town or area, e.g. Likoni, Mombasa")
    password1 = forms.CharField(label="Password", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Confirm password", widget=forms.PasswordInput)

    def clean_phone(self):
        phone = normalize_phone(self.cleaned_data["phone"])
        if not PHONE_PATTERN.match(phone):
            raise forms.ValidationError("Enter a Kenyan mobile number, e.g. 0712 345 678.")
        if User.objects.filter(phone=phone).exists():
            raise forms.ValidationError("This phone number is already registered. Try logging in.")
        return phone

    def clean(self):
        cleaned = super().clean()
        p1, p2 = cleaned.get("password1"), cleaned.get("password2")
        if p1 and p2:
            if p1 != p2:
                self.add_error("password2", "The two passwords do not match.")
            else:
                try:
                    validate_password(p1)
                except forms.ValidationError as error:
                    self.add_error("password1", error)
        return cleaned

    def create_profile(self, user):
        WorkerProfile.objects.create(user=user, location=self.cleaned_data["location"])

    @transaction.atomic
    def save(self, role):
        data = self.cleaned_data
        user = User(username=data["phone"], phone=data["phone"], first_name=data["full_name"], role=role)
        user.set_password(data["password1"])
        user.save()
        self.create_profile(user)
        return user


class EmployerRegisterForm(WorkerRegisterForm):
    employer_type = forms.ChoiceField(choices=EmployerProfile.Type.choices, required=False)
    business_name = forms.CharField(max_length=120, required=False)
    location = forms.CharField(max_length=100, label="Business location", help_text="e.g. Industrial Area, Nairobi")
    field_order = ["full_name", "business_name", "phone", "location", "password1", "password2"]

    def clean(self):
        cleaned = super().clean()
        cleaned["employer_type"] = cleaned.get("employer_type") or EmployerProfile.Type.BUSINESS
        if cleaned["employer_type"] == EmployerProfile.Type.BUSINESS and not cleaned.get("business_name"):
            self.add_error("business_name", "Enter your business name.")
        return cleaned

    def create_profile(self, user):
        data = self.cleaned_data
        EmployerProfile.objects.create(user=user, employer_type=data["employer_type"],
                                       business_name=data.get("business_name", ""), location=data["location"])
