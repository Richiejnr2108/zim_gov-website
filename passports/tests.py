import io
import shutil
import tempfile
from datetime import date, timedelta

from django.contrib.auth.models import Group, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from accounts.models import OFFICER_GROUP

from .models import ApplicationEvent, PassportOffice, RenewalApplication

TMP_MEDIA = tempfile.mkdtemp()


def make_png():
    buf = io.BytesIO()
    Image.new("RGB", (10, 10), "white").save(buf, "PNG")
    return buf.getvalue()


PNG = make_png()
PASSWORD = "Str0ng-pass-phrase!"


def files():
    return {
        "photo": SimpleUploadedFile("p.png", PNG, content_type="image/png"),
        "old_passport_scan": SimpleUploadedFile("pp.pdf", b"%PDF-1.4 test", content_type="application/pdf"),
        "national_id_scan": SimpleUploadedFile("id.pdf", b"%PDF-1.4 test", content_type="application/pdf"),
    }


def make_user(email="tendai@example.com", **extra):
    return User.objects.create_user(username=email, email=email, password=PASSWORD, first_name="Tendai", **extra)


class ApplicationTestMixin:
    def valid_data(self, **overrides):
        data = {
            "first_names": "Tendai", "surname": "Moyo",
            "date_of_birth": "1990-05-14", "gender": "F", "place_of_birth": "Harare",
            "national_id_number": "63-1234567-a-42",
            "old_passport_number": "fn123456",
            "old_passport_issue_date": "2015-01-10",
            "old_passport_expiry_date": "2025-01-09",
            "email": "tendai@example.com", "phone": "+263771234567",
            "residential_address": "12 Samora Machel Ave, Harare",
            "service_type": "ordinary", "collection_office": PassportOffice.objects.first().pk,
            "declaration_accepted": "on",
        }
        data.update(overrides)
        data.update(files())
        return data

    def submit(self, client=None, **overrides):
        client = client or self.client
        client.post(reverse("passports:apply"), self.valid_data(**overrides))
        return RenewalApplication.objects.latest("created_at")


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class RenewalFlowTests(ApplicationTestMixin, TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.user = make_user()
        self.client.login(username=self.user.email, password=PASSWORD)

    def test_public_pages_load(self):
        self.client.logout()
        for name in ["core:home", "passports:requirements", "passports:track", "core:faq", "core:contact", "core:cookies"]:
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 200, name)
            self.assertContains(r, "Zim.gov")
            self.assertContains(r, "emblem.svg")
            self.assertContains(r, "customercare@zimimmigration.gov.zw")
            self.assertNotContains(r, "zim-flag.svg")

    def test_offices_seeded(self):
        self.assertGreaterEqual(PassportOffice.objects.count(), 5)

    def test_apply_requires_login(self):
        self.client.logout()
        r = self.client.get(reverse("passports:apply"))
        self.assertRedirects(r, reverse("accounts:login") + "?next=" + reverse("passports:apply"))

    def test_submit_and_track(self):
        r = self.client.post(reverse("passports:apply"), self.valid_data())
        app = RenewalApplication.objects.get()
        self.assertRedirects(r, reverse("passports:success", args=[app.reference]))
        self.assertEqual(app.applicant, self.user)
        self.assertEqual(app.national_id_number, "63-1234567-A-42")
        self.assertEqual(app.old_passport_number, "FN123456")
        self.assertTrue(app.reference.startswith("ZP-"))
        self.assertTrue(ApplicationEvent.objects.filter(application=app).exists())

        r = self.client.get(reverse("passports:success", args=[app.reference]))
        self.assertContains(r, app.reference)

        r = self.client.post(reverse("passports:track"), {
            "reference": app.reference.lower(), "national_id_number": "63-1234567-A-42",
        })
        self.assertContains(r, "Submitted")
        self.assertContains(r, "Tendai Moyo")

    def test_dashboard_lists_only_own_applications(self):
        mine = self.submit()
        other = make_user("other@example.com")
        c2 = self.client_class()
        c2.login(username=other.email, password=PASSWORD)
        theirs = self.submit(client=c2)
        r = self.client.get(reverse("accounts:dashboard"))
        self.assertContains(r, mine.reference)
        self.assertNotContains(r, theirs.reference)

    def test_detail_and_documents_hidden_from_other_users(self):
        app = self.submit()
        other = make_user("other@example.com")
        c2 = self.client_class()
        c2.login(username=other.email, password=PASSWORD)
        self.assertEqual(c2.get(reverse("passports:detail", args=[app.reference])).status_code, 404)
        self.assertEqual(c2.get(reverse("passports:document", args=[app.reference, "photo"])).status_code, 404)
        self.assertEqual(c2.get(reverse("passports:success", args=[app.reference])).status_code, 404)

    def test_owner_can_download_document(self):
        app = self.submit()
        r = self.client.get(reverse("passports:document", args=[app.reference, "photo"]))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Cache-Control"], "private, no-store")
        self.assertEqual(self.client.get(reverse("passports:document", args=[app.reference, "email"])).status_code, 404)

    def test_track_wrong_id_hides_record(self):
        app = self.submit()
        r = self.client.post(reverse("passports:track"), {
            "reference": app.reference, "national_id_number": "99-9999999-Z-99",
        })
        self.assertNotContains(r, "Tendai Moyo")
        self.assertContains(r, "No application matches")

    def test_rejects_unexpired_passport(self):
        future = (date.today() + timedelta(days=200)).isoformat()
        r = self.client.post(reverse("passports:apply"), self.valid_data(old_passport_expiry_date=future))
        self.assertEqual(RenewalApplication.objects.count(), 0)
        self.assertContains(r, "still valid")

    def test_rejects_bad_id_format(self):
        r = self.client.post(reverse("passports:apply"), self.valid_data(national_id_number="12345"))
        self.assertEqual(RenewalApplication.objects.count(), 0)
        self.assertContains(r, "valid Zimbabwe national ID")

    def test_declaration_required(self):
        data = self.valid_data()
        data.pop("declaration_accepted")
        self.client.post(reverse("passports:apply"), data)
        self.assertEqual(RenewalApplication.objects.count(), 0)


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class OfficerPortalTests(ApplicationTestMixin, TestCase):
    def setUp(self):
        self.citizen = make_user()
        self.client.login(username=self.citizen.email, password=PASSWORD)
        self.app = self.submit()
        self.officer = make_user("officer@example.com")
        self.officer.groups.add(Group.objects.get(name=OFFICER_GROUP))
        self.oc = self.client_class()
        self.oc.login(username=self.officer.email, password=PASSWORD)

    def test_citizen_cannot_open_officer_portal(self):
        self.assertEqual(self.client.get(reverse("passports:officer_queue")).status_code, 403)
        self.assertEqual(self.client.post(
            reverse("passports:officer_detail", args=[self.app.reference]), {"status": "ready"}
        ).status_code, 403)

    def test_anonymous_cannot_open_officer_portal(self):
        anon = self.client_class()
        self.assertEqual(anon.get(reverse("passports:officer_queue")).status_code, 403)

    def test_officer_sees_queue_and_documents(self):
        r = self.oc.get(reverse("passports:officer_queue"), {"q": "Moyo"})
        self.assertContains(r, self.app.reference)
        self.assertEqual(self.oc.get(reverse("passports:document", args=[self.app.reference, "national_id_scan"])).status_code, 200)

    def test_officer_status_change_is_audited_and_shown_to_citizen(self):
        r = self.oc.post(reverse("passports:officer_detail", args=[self.app.reference]), {
            "status": "awaiting_biometrics", "biometrics_appointment": "2026-12-20T09:30",
            "staff_notes": "Please arrive 15 minutes early.",
        })
        self.assertRedirects(r, reverse("passports:officer_detail", args=[self.app.reference]))
        self.app.refresh_from_db()
        self.assertEqual(self.app.status, "awaiting_biometrics")
        event = self.app.events.filter(actor=self.officer).get()
        self.assertEqual(event.from_status, "submitted")
        r = self.client.get(reverse("passports:detail", args=[self.app.reference]))
        self.assertContains(r, "Please arrive 15 minutes early.")
        self.assertContains(r, "Status changed to Awaiting biometrics appointment")
