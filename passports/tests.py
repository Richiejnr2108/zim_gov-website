import io
import shutil
import tempfile
from datetime import date, timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import PassportOffice, RenewalApplication

TMP_MEDIA = tempfile.mkdtemp()

def make_png():
    buf = io.BytesIO()
    Image.new("RGB", (10, 10), "white").save(buf, "PNG")
    return buf.getvalue()


PNG = make_png()


def files():
    return {
        "photo": SimpleUploadedFile("p.png", PNG, content_type="image/png"),
        "old_passport_scan": SimpleUploadedFile("pp.pdf", b"%PDF-1.4 test", content_type="application/pdf"),
        "national_id_scan": SimpleUploadedFile("id.pdf", b"%PDF-1.4 test", content_type="application/pdf"),
    }


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class RenewalFlowTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.office = PassportOffice.objects.first()  # seeded by migration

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
            "service_type": "ordinary", "collection_office": self.office.pk,
            "declaration_accepted": "on",
        }
        data.update(overrides)
        data.update(files())
        return data

    def test_pages_load(self):
        for name in ["home", "requirements", "apply", "track"]:
            r = self.client.get(reverse(f"passports:{name}"))
            self.assertEqual(r.status_code, 200, name)
            self.assertContains(r, "Zim.gov")

    def test_offices_seeded(self):
        self.assertGreaterEqual(PassportOffice.objects.count(), 5)

    def test_submit_and_track(self):
        r = self.client.post(reverse("passports:apply"), self.valid_data())
        app = RenewalApplication.objects.get()
        self.assertRedirects(r, reverse("passports:success", args=[app.reference]))
        self.assertEqual(app.national_id_number, "63-1234567-A-42")
        self.assertEqual(app.old_passport_number, "FN123456")
        self.assertTrue(app.reference.startswith("ZP-"))

        r = self.client.get(reverse("passports:success", args=[app.reference]))
        self.assertContains(r, app.reference)

        r = self.client.post(reverse("passports:track"), {
            "reference": app.reference.lower(), "national_id_number": "63-1234567-A-42",
        })
        self.assertContains(r, "Submitted")
        self.assertContains(r, "Tendai Moyo")

    def test_track_wrong_id_hides_record(self):
        self.client.post(reverse("passports:apply"), self.valid_data())
        app = RenewalApplication.objects.get()
        r = self.client.post(reverse("passports:track"), {
            "reference": app.reference, "national_id_number": "99-9999999-Z-99",
        })
        self.assertNotContains(r, "Tendai")
        self.assertContains(r, "No application matches")

    def test_success_page_not_viewable_by_others(self):
        self.client.post(reverse("passports:apply"), self.valid_data())
        app = RenewalApplication.objects.get()
        other = self.client_class()
        r = other.get(reverse("passports:success", args=[app.reference]))
        self.assertRedirects(r, reverse("passports:track"))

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
