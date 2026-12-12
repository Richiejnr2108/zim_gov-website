from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Profile

PASSWORD = "Str0ng-pass-phrase!"


class SignUpTests(TestCase):
    def data(self, **kw):
        d = {
            "first_name": "Rudo", "last_name": "Chikwanha", "email": "Rudo@Example.com",
            "phone": "+263771234567", "national_id_number": "63-1234567-a-42",
            "password1": PASSWORD, "password2": PASSWORD, "accept_terms": "on",
        }
        d.update(kw)
        return d

    def test_signup_creates_user_profile_and_signs_in(self):
        r = self.client.post(reverse("accounts:signup"), self.data())
        self.assertRedirects(r, reverse("accounts:dashboard"))
        user = User.objects.get()
        self.assertEqual(user.email, "rudo@example.com")
        self.assertEqual(user.profile.national_id_number, "63-1234567-A-42")
        self.assertIn("_auth_user_id", self.client.session)

    def test_duplicate_email_rejected(self):
        User.objects.create_user("rudo@example.com", "rudo@example.com", PASSWORD)
        r = self.client.post(reverse("accounts:signup"), self.data())
        self.assertContains(r, "already exists")

    def test_weak_password_rejected(self):
        r = self.client.post(reverse("accounts:signup"), self.data(password1="12345678", password2="12345678"))
        self.assertEqual(User.objects.count(), 0)
        self.assertContains(r, "too short")

    def test_terms_required(self):
        d = self.data()
        d.pop("accept_terms")
        self.client.post(reverse("accounts:signup"), d)
        self.assertEqual(User.objects.count(), 0)

    def test_signup_ignores_offsite_next(self):
        r = self.client.post(reverse("accounts:signup") + "?next=https://evil.example/", self.data())
        self.assertRedirects(r, reverse("accounts:dashboard"))


class LoginTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user("tendai@example.com", "tendai@example.com", PASSWORD, first_name="Tendai")
        Profile.objects.create(user=self.user)

    def login(self, password=PASSWORD, **extra):
        return self.client.post(reverse("accounts:login"), {"username": "TENDAI@example.com", "password": password, **extra})

    def test_login_with_email_case_insensitive(self):
        r = self.login()
        self.assertRedirects(r, reverse("accounts:dashboard"))

    def test_session_short_by_default_long_with_remember_me(self):
        self.login()
        self.assertEqual(self.client.session.get_expiry_age(), 30 * 60)
        self.client.logout()
        self.login(remember_me="on")
        self.assertEqual(self.client.session.get_expiry_age(), 14 * 24 * 3600)

    def test_session_cookie_flags(self):
        r = self.login()
        cookie = r.cookies["zg_session"]
        self.assertTrue(cookie["httponly"])
        self.assertEqual(cookie["samesite"], "Lax")

    def test_lockout_after_repeated_failures(self):
        for _ in range(5):
            self.login(password="wrong")
        r = self.login()  # correct password, but locked
        self.assertContains(r, "Too many failed sign-in attempts")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_requires_post(self):
        self.login()
        self.assertEqual(self.client.get(reverse("accounts:logout")).status_code, 405)
        self.client.post(reverse("accounts:logout"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_dashboard_requires_login(self):
        r = self.client.get(reverse("accounts:dashboard"))
        self.assertRedirects(r, reverse("accounts:login") + "?next=" + reverse("accounts:dashboard"))

    def test_profile_update(self):
        self.login()
        r = self.client.post(reverse("accounts:profile"), {
            "first_name": "Tendai", "last_name": "Moyo", "phone": "+263772000000", "national_id_number": "63-1234567-A-42",
        })
        self.assertRedirects(r, reverse("accounts:profile"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.last_name, "Moyo")

    def test_password_reset_sends_email(self):
        self.client.post(reverse("accounts:password_reset"), {"email": "tendai@example.com"})
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/account/password/reset/", mail.outbox[0].body)


class EnsureSuperuserCommandTests(TestCase):
    def test_creates_then_updates_admin(self):
        from io import StringIO
        from unittest import mock

        from django.contrib.auth import get_user_model
        from django.core.management import call_command

        env = {"DJANGO_SUPERUSER_USERNAME": "boss", "DJANGO_SUPERUSER_EMAIL": "boss@example.com",
               "DJANGO_SUPERUSER_PASSWORD": "correct-horse-battery"}
        with mock.patch.dict("os.environ", env):
            out = StringIO(); call_command("ensure_superuser", stdout=out)
            self.assertIn("Created", out.getvalue())
            self.assertNotIn("correct-horse-battery", out.getvalue())
        user = get_user_model().objects.get(username="boss")
        self.assertTrue(user.is_superuser and user.is_staff)
        self.assertTrue(user.check_password("correct-horse-battery"))

        env["DJANGO_SUPERUSER_PASSWORD"] = "a-new-long-password"
        with mock.patch.dict("os.environ", env):
            out = StringIO(); call_command("ensure_superuser", stdout=out)
            self.assertIn("Updated", out.getvalue())
        user.refresh_from_db()
        self.assertTrue(user.check_password("a-new-long-password"))

    def test_skips_without_env(self):
        from io import StringIO
        from unittest import mock

        from django.core.management import call_command

        with mock.patch.dict("os.environ", {}, clear=True):
            out = StringIO(); call_command("ensure_superuser", stdout=out)
        self.assertIn("No admin account created", out.getvalue())
