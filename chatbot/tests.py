import json
from datetime import date

from django.test import TestCase
from django.urls import reverse

from passports.models import PassportOffice, RenewalApplication

from .engine import match_intent
from .models import ChatMessage


class IntentTests(TestCase):
    def test_matching(self):
        cases = {
            "hi there": "greeting",
            "how do I renew my expired passport?": "steps",
            "what documents do I need": "documents",
            "how much does it cost": "fees",
            "how long does processing take": "time",
            "can I wear glasses in the photo": "photo",
            "my passport was stolen": "lost",
            "I live in the UK diaspora": "diaspora",
            "passport for my child": "minor",
            "do I need biometrics": "biometrics",
        }
        for msg, expected in cases.items():
            self.assertEqual(match_intent(msg), expected, msg)

    def test_unknown(self):
        self.assertIsNone(match_intent("zzzz qqqq"))


class ChatApiTests(TestCase):
    def ask(self, text):
        r = self.client.post(reverse("chatbot:api"), json.dumps({"message": text}), content_type="application/json")
        self.assertEqual(r.status_code, 200)
        return r.json()

    def test_greeting_has_quick_replies(self):
        data = self.ask("hello")
        self.assertIn("passport assistant", data["reply"])
        self.assertIn("Fees", data["quick_replies"])

    def test_steps_links_to_form(self):
        data = self.ask("How do I renew?")
        self.assertIn("5 steps", data["reply"])
        self.assertEqual(data["link"]["url"], reverse("passports:apply"))

    def test_fallback(self):
        data = self.ask("asdfgh")
        self.assertIn("didn't quite get that", data["reply"])

    def test_get_not_allowed(self):
        self.assertEqual(self.client.get(reverse("chatbot:api")).status_code, 405)

    def test_tracking_flow_and_redaction(self):
        app = RenewalApplication.objects.create(
            first_names="Farai", surname="Ncube", date_of_birth=date(1988, 3, 2), gender="M",
            place_of_birth="Bulawayo", national_id_number="08-7654321-B-08",
            old_passport_number="FN654321", old_passport_issue_date=date(2014, 1, 1),
            old_passport_expiry_date=date(2024, 1, 1), email="f@example.com", phone="+263712345678",
            residential_address="Bulawayo", collection_office=PassportOffice.objects.first(),
            photo="x.png", old_passport_scan="x.pdf", national_id_scan="x.pdf",
            status=RenewalApplication.Status.PRINTING,
        )
        self.assertIn("reference number", self.ask("Track my application")["reply"])
        self.assertIn("national ID", self.ask(app.reference.lower())["reply"])
        data = self.ask("08-7654321-B-08")
        self.assertIn("Passport being printed", data["reply"])
        # The ID number must not be stored in the chat log.
        self.assertFalse(ChatMessage.objects.filter(user_message__contains="7654321").exists())

    def test_tracking_wrong_id(self):
        self.ask("check status")
        self.ask("ZP-2026-AAAAAA")
        self.assertIn("couldn't find", self.ask("00-0000000-A-00")["reply"])

    def test_cancel_flow(self):
        self.ask("track")
        self.assertIn("what would you like", self.ask("cancel")["reply"])
        self.assertIn("Renewal fees", self.ask("fees")["reply"])
