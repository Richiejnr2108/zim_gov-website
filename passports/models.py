import secrets
from datetime import date

from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone

national_id_validator = RegexValidator(
    regex=r"^\d{2}-?\d{6,7}-?[A-Z]-?\d{2}$",
    message="Enter a valid Zimbabwe national ID, e.g. 63-1234567-A-42.",
)
passport_number_validator = RegexValidator(
    regex=r"^[A-Z]{1,2}\d{6,7}$",
    message="Enter a valid passport number, e.g. FN123456 or AB1234567.",
)
phone_validator = RegexValidator(
    regex=r"^\+?\d{9,15}$",
    message="Enter a valid phone number, e.g. +263771234567.",
)


def generate_reference():
    """Reference like ZP-2026-8F3K2Q (easy to read out over the phone)."""
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    code = "".join(secrets.choice(alphabet) for _ in range(6))
    return f"ZP-{timezone.now().year}-{code}"


class PassportOffice(models.Model):
    """Registrar General office where the applicant does biometrics / collects."""

    name = models.CharField(max_length=120)
    city = models.CharField(max_length=80)
    address = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["city", "name"]

    def __str__(self):
        return f"{self.name} ({self.city})"


class RenewalApplication(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        UNDER_REVIEW = "under_review", "Under review"
        AWAITING_BIOMETRICS = "awaiting_biometrics", "Awaiting biometrics appointment"
        PRINTING = "printing", "Passport being printed"
        READY = "ready", "Ready for collection"
        COLLECTED = "collected", "Collected"
        REJECTED = "rejected", "Rejected — see notes"

    class ServiceType(models.TextChoices):
        ORDINARY = "ordinary", "Ordinary"
        EXPRESS = "express", "Express"
        EMERGENCY = "emergency", "Emergency"

    class Gender(models.TextChoices):
        FEMALE = "F", "Female"
        MALE = "M", "Male"

    reference = models.CharField(max_length=20, unique=True, default=generate_reference, editable=False)
    applicant = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="applications", help_text="Account that submitted the application.",
    )

    # Personal details
    first_names = models.CharField(max_length=120)
    surname = models.CharField(max_length=80)
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=1, choices=Gender.choices)
    place_of_birth = models.CharField(max_length=120)
    national_id_number = models.CharField(max_length=20, validators=[national_id_validator])

    # Expired passport
    old_passport_number = models.CharField(max_length=12, validators=[passport_number_validator])
    old_passport_issue_date = models.DateField()
    old_passport_expiry_date = models.DateField()

    # Contact
    email = models.EmailField()
    phone = models.CharField(max_length=16, validators=[phone_validator])
    residential_address = models.TextField()

    # Service
    service_type = models.CharField(max_length=12, choices=ServiceType.choices, default=ServiceType.ORDINARY)
    collection_office = models.ForeignKey(PassportOffice, on_delete=models.PROTECT, related_name="applications")

    # Uploads
    photo = models.ImageField(upload_to="applications/photos/")
    old_passport_scan = models.FileField(upload_to="applications/old_passports/")
    national_id_scan = models.FileField(upload_to="applications/national_ids/")

    # Processing
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.SUBMITTED)
    staff_notes = models.TextField(blank=True, help_text="Shown to the applicant on the tracking page.")
    biometrics_appointment = models.DateTimeField(null=True, blank=True)
    declaration_accepted = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.reference} — {self.surname}, {self.first_names}"

    @property
    def full_name(self):
        return f"{self.first_names} {self.surname}"

    @property
    def days_since_expiry(self):
        return (date.today() - self.old_passport_expiry_date).days

    def can_be_viewed_by(self, user):
        """Authorization rule: the applicant themself, or a passport officer."""
        if not user.is_authenticated:
            return False
        return self.applicant_id == user.pk or user.has_perm("passports.view_renewalapplication")

    @property
    def fee_amount(self):
        from chatbot.knowledge import FEE_AMOUNTS
        return FEE_AMOUNTS[self.service_type]

    @property
    def paid_payment(self):
        # Uses the prefetch cache when the view prefetched payments.
        return next((p for p in self.payments.all() if p.status == "paid"), None)

    @property
    def is_paid(self):
        return self.paid_payment is not None

    @property
    def can_pay(self):
        return not self.is_paid and self.status not in (self.Status.REJECTED, self.Status.COLLECTED)

    @property
    def progress_step(self):
        """1-5 index for the progress bar on the tracking page."""
        order = [
            self.Status.SUBMITTED,
            self.Status.UNDER_REVIEW,
            self.Status.AWAITING_BIOMETRICS,
            self.Status.PRINTING,
            self.Status.READY,
        ]
        if self.status == self.Status.COLLECTED:
            return 5
        if self.status in order:
            return order.index(self.status) + 1
        return 0


class ApplicationEvent(models.Model):
    """Audit trail: who changed what, and when. Shown to the applicant as a timeline."""

    application = models.ForeignKey(RenewalApplication, on_delete=models.CASCADE, related_name="events")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    from_status = models.CharField(max_length=24, blank=True)
    to_status = models.CharField(max_length=24, blank=True)
    message = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.application.reference}: {self.message}"
