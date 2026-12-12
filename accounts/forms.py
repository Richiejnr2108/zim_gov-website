import hashlib

from django import forms
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.cache import cache

from passports.models import national_id_validator, phone_validator

from .models import Profile

User = get_user_model()


class SignUpForm(UserCreationForm):
    first_name = forms.CharField(max_length=120, label="First name(s)")
    last_name = forms.CharField(max_length=80, label="Surname")
    email = forms.EmailField(label="Email address", help_text="You'll use this to sign in.")
    phone = forms.CharField(
        max_length=16, validators=[phone_validator], label="Mobile number",
        widget=forms.TextInput(attrs={"placeholder": "+263771234567", "autocomplete": "tel"}),
    )
    national_id_number = forms.CharField(
        max_length=20, label="National ID number",
        widget=forms.TextInput(attrs={"placeholder": "63-1234567-A-42"}),
    )
    accept_terms = forms.BooleanField(
        label="I agree to the terms of use and have read the privacy notice.", required=True,
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("first_name", "last_name", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].widget.attrs.update({"autocomplete": "email", "autofocus": True})
        self.fields["first_name"].widget.attrs["autocomplete"] = "given-name"
        self.fields["last_name"].widget.attrs["autocomplete"] = "family-name"

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists() or User.objects.filter(username__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists. Try signing in instead.")
        return email

    def clean_national_id_number(self):
        value = self.cleaned_data["national_id_number"].upper().replace(" ", "")
        national_id_validator(value)  # validate after normalising, so lower-case input is accepted
        return value

    def _post_clean(self):
        # Username = email, set before password validators compare against user attributes.
        if self.cleaned_data.get("email"):
            self.instance.username = self.cleaned_data["email"]
        super()._post_clean()

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data["email"]
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
            Profile.objects.create(
                user=user,
                phone=self.cleaned_data["phone"],
                national_id_number=self.cleaned_data["national_id_number"],
            )
        return user


class LoginForm(AuthenticationForm):
    """Email + password, optional 'keep me signed in', and lockout after repeated failures."""

    remember_me = forms.BooleanField(required=False, label="Keep me signed in on this device for 14 days")

    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": "The email address or password is incorrect.",
        "locked": "Too many failed sign-in attempts. Please wait 15 minutes or reset your password.",
    }

    def __init__(self, request=None, *args, **kwargs):
        super().__init__(request, *args, **kwargs)
        self.fields["username"].label = "Email address"
        self.fields["username"].widget.attrs.update({"autocomplete": "email", "placeholder": "you@example.com"})

    def _key(self):
        ident = (self.data.get("username") or "").strip().lower()
        ip = self.request.META.get("REMOTE_ADDR", "") if self.request else ""
        return "login-fail:" + hashlib.sha256(f"{ident}|{ip}".encode()).hexdigest()

    def clean(self):
        key = self._key()
        if cache.get(key, 0) >= settings.LOGIN_MAX_ATTEMPTS:
            raise forms.ValidationError(self.error_messages["locked"], code="locked")
        try:
            cleaned = super().clean()
        except forms.ValidationError:
            try:
                cache.incr(key)
            except ValueError:
                cache.set(key, 1, settings.LOGIN_LOCKOUT_SECONDS)
            raise
        cache.delete(key)
        return cleaned


class ProfileForm(forms.ModelForm):
    first_name = forms.CharField(max_length=120, label="First name(s)")
    last_name = forms.CharField(max_length=80, label="Surname")

    class Meta:
        model = Profile
        fields = ("phone", "national_id_number")
        labels = {"phone": "Mobile number", "national_id_number": "National ID number"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        user = self.instance.user
        self.fields["first_name"].initial = user.first_name
        self.fields["last_name"].initial = user.last_name
        self.order_fields(["first_name", "last_name", "phone", "national_id_number"])

    def clean_national_id_number(self):
        return self.cleaned_data["national_id_number"].upper().replace(" ", "")

    def save(self, commit=True):
        profile = super().save(commit=commit)
        profile.user.first_name = self.cleaned_data["first_name"]
        profile.user.last_name = self.cleaned_data["last_name"]
        if commit:
            profile.user.save(update_fields=["first_name", "last_name"])
        return profile
