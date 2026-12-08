from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.db import transaction

from .models import EmployerProfile, User, WorkerProfile
from .utils import PHONE_PATTERN, looks_like_phone, normalize_phone


class PhoneAuthenticationForm(AuthenticationForm):
    """Login form where the 'username' is the phone number (any common format is accepted)."""

    username = forms.CharField(label="Phone number", widget=forms.TextInput(attrs={"autofocus": True, "inputmode": "tel"}))

    def clean_username(self):
        value = self.cleaned_data["username"].strip()
        # The site owner's admin account may log in with a normal username such as "admin".
        return normalize_phone(value) if looks_like_phone(value) else value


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
    business_name = forms.CharField(max_length=120)
    location = forms.CharField(max_length=100, label="Business location", help_text="e.g. Industrial Area, Nairobi")
    field_order = ["full_name", "business_name", "phone", "location", "password1", "password2"]

    def create_profile(self, user):
        EmployerProfile.objects.create(
            user=user, business_name=self.cleaned_data["business_name"], location=self.cleaned_data["location"]
        )


class WorkerProfileForm(forms.ModelForm):
    full_name = forms.CharField(max_length=100)

    class Meta:
        model = WorkerProfile
        fields = ["full_name", "photo", "location", "experience_years", "skills", "bio", "id_number", "is_available"]
        widgets = {"skills": forms.CheckboxSelectMultiple, "bio": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["full_name"].initial = self.instance.user.first_name

    def save(self, commit=True):
        profile = super().save(commit=commit)
        profile.user.first_name = self.cleaned_data["full_name"]
        profile.user.save(update_fields=["first_name"])
        return profile


class EmployerProfileForm(forms.ModelForm):
    class Meta:
        model = EmployerProfile
        fields = ["business_name", "logo", "location", "description"]
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}
