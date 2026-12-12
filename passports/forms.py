from datetime import date

from django import forms

from .models import PassportOffice, RenewalApplication

MAX_UPLOAD_MB = 5


def _check_size(f, label):
    if f and f.size > MAX_UPLOAD_MB * 1024 * 1024:
        raise forms.ValidationError(f"{label} must be smaller than {MAX_UPLOAD_MB} MB.")
    return f


class RenewalApplicationForm(forms.ModelForm):
    declaration_accepted = forms.BooleanField(
        required=True,
        label="I declare that the information given is true and that my previous passport has expired.",
    )

    class Meta:
        model = RenewalApplication
        fields = [
            "first_names", "surname", "date_of_birth", "gender", "place_of_birth",
            "national_id_number",
            "old_passport_number", "old_passport_issue_date", "old_passport_expiry_date",
            "email", "phone", "residential_address",
            "service_type", "collection_office",
            "photo", "old_passport_scan", "national_id_scan",
            "declaration_accepted",
        ]
        widgets = {
            "date_of_birth": forms.DateInput(attrs={"type": "date"}),
            "old_passport_issue_date": forms.DateInput(attrs={"type": "date"}),
            "old_passport_expiry_date": forms.DateInput(attrs={"type": "date"}),
            "residential_address": forms.Textarea(attrs={"rows": 3}),
            "national_id_number": forms.TextInput(attrs={"placeholder": "63-1234567-A-42"}),
            "old_passport_number": forms.TextInput(attrs={"placeholder": "FN123456"}),
            "phone": forms.TextInput(attrs={"placeholder": "+263771234567", "autocomplete": "tel"}),
            "photo": forms.ClearableFileInput(attrs={"accept": "image/jpeg,image/png", "data-preview": "photo-preview"}),
            "old_passport_scan": forms.ClearableFileInput(attrs={"accept": "image/jpeg,image/png,application/pdf"}),
            "national_id_scan": forms.ClearableFileInput(attrs={"accept": "image/jpeg,image/png,application/pdf"}),
        }
        labels = {
            "first_names": "First name(s)",
            "national_id_number": "National ID number",
            "old_passport_number": "Expired passport number",
            "old_passport_issue_date": "Expired passport — date of issue",
            "old_passport_expiry_date": "Expired passport — date of expiry",
            "photo": "Recent passport-size photo (JPG/PNG)",
            "old_passport_scan": "Scan of expired passport bio-data page",
            "national_id_scan": "Scan of national ID",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["collection_office"].queryset = PassportOffice.objects.filter(is_active=True)
        self.fields["collection_office"].empty_label = "Choose an office"

    # Normalise IDs to upper case so the regex validators work on lower-case input.
    def clean_national_id_number(self):
        return self.cleaned_data["national_id_number"].upper().replace(" ", "")

    def clean_old_passport_number(self):
        return self.cleaned_data["old_passport_number"].upper().replace(" ", "")

    def clean_photo(self):
        return _check_size(self.cleaned_data.get("photo"), "Photo")

    def clean_old_passport_scan(self):
        return _check_size(self.cleaned_data.get("old_passport_scan"), "Passport scan")

    def clean_national_id_scan(self):
        return _check_size(self.cleaned_data.get("national_id_scan"), "ID scan")

    def clean(self):
        cleaned = super().clean()
        dob = cleaned.get("date_of_birth")
        issued = cleaned.get("old_passport_issue_date")
        expiry = cleaned.get("old_passport_expiry_date")
        today = date.today()

        if dob and dob >= today:
            self.add_error("date_of_birth", "Date of birth must be in the past.")
        if issued and expiry and expiry <= issued:
            self.add_error("old_passport_expiry_date", "Expiry date must be after the issue date.")
        if expiry and expiry >= today:
            self.add_error(
                "old_passport_expiry_date",
                "This service is for passports that have already expired. "
                "Your passport is still valid.",
            )
        return cleaned


class OfficerUpdateForm(forms.ModelForm):
    """What a passport officer may change. Applicant data stays read-only."""

    class Meta:
        model = RenewalApplication
        fields = ["status", "biometrics_appointment", "staff_notes"]
        widgets = {
            "biometrics_appointment": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "staff_notes": forms.Textarea(attrs={"rows": 4}),
        }
        labels = {"staff_notes": "Note to applicant (visible to them)"}


class TrackApplicationForm(forms.Form):
    reference = forms.CharField(
        max_length=20, label="Application reference",
        widget=forms.TextInput(attrs={"placeholder": "ZP-2026-ABC123"}),
    )
    national_id_number = forms.CharField(
        max_length=20, label="National ID number",
        widget=forms.TextInput(attrs={"placeholder": "63-1234567-A-42"}),
    )

    def clean_reference(self):
        return self.cleaned_data["reference"].strip().upper()

    def clean_national_id_number(self):
        return self.cleaned_data["national_id_number"].upper().replace(" ", "")
