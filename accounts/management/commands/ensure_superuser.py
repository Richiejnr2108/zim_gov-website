"""
Create (or update) the site's admin account from environment variables.

Used by build.sh on Render, so an admin login always exists after a deploy,
even though the free plan's database starts fresh each time.

    DJANGO_SUPERUSER_USERNAME   e.g. richard
    DJANGO_SUPERUSER_EMAIL      e.g. you@example.com
    DJANGO_SUPERUSER_PASSWORD   a strong password

Run locally too:  python manage.py ensure_superuser
"""
import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Create or update the admin account from DJANGO_SUPERUSER_* environment variables."

    def handle(self, *args, **options):
        username = os.environ.get("DJANGO_SUPERUSER_USERNAME", "").strip()
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "").strip()
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")

        missing = [name for name, value in (
            ("DJANGO_SUPERUSER_USERNAME", username),
            ("DJANGO_SUPERUSER_EMAIL", email),
            ("DJANGO_SUPERUSER_PASSWORD", password),
        ) if not value]
        if missing:
            self.stdout.write(self.style.WARNING(
                "No admin account created: set " + ", ".join(missing) + " in the environment."
            ))
            return
        if len(password) < 10:
            raise CommandError("DJANGO_SUPERUSER_PASSWORD must be at least 10 characters.")

        User = get_user_model()
        user, created = User.objects.get_or_create(username=username, defaults={"email": email})
        user.email = email
        user.is_staff = True
        user.is_superuser = True
        user.is_active = True
        user.set_password(password)  # keeps the password in sync with the environment
        user.save()

        action = "Created" if created else "Updated"
        # Never print the password.
        self.stdout.write(self.style.SUCCESS(f"{action} admin account '{username}' ({email})."))
