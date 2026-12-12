from django.conf import settings
from django.db import models

from passports.models import national_id_validator, phone_validator

OFFICER_GROUP = "Passport Officers"


class Profile(models.Model):
    """Extra citizen details kept alongside Django's built-in User."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    phone = models.CharField(max_length=16, blank=True, validators=[phone_validator])
    national_id_number = models.CharField(max_length=20, blank=True, validators=[national_id_validator])
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Profile of {self.user}"
