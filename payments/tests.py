from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from passports.models import PassportOffice, RenewalApplication
from passports.tests import PASSWORD, TMP_MEDIA, ApplicationTestMixin

from .gateways.mock import sign
from .models import Payment


@override_settings(MEDIA_ROOT=TMP_MEDIA, PAYMENT_GATEWAY="mock", PAYMENTS_ALLOW_MOCK=True)
class PaymentFlowTests(ApplicationTestMixin, TestCase):
    def setUp(self):
        self.user = User.objects.create_user("t@example.com", "t@example.com", PASSWORD)
        self.client.login(username="t@example.com", password=PASSWORD)
        self.app = self.submit(service_type="express")

    def start(self, client=None):
        return (client or self.client).post(reverse("payments:start", args=[self.app.reference]))

    def test_full_mock_payment(self):
        r = self.start()
        payment = Payment.objects.get()
        self.assertEqual(payment.amount, Decimal("220.00"))  # from server-side fee table
        self.assertRedirects(r, reverse("payments:mock_checkout", args=[payment.reference]))
        r = self.client.post(reverse("payments:mock_checkout", args=[payment.reference]), {"action": "pay"})
        self.assertRedirects(r, reverse("payments:return", args=[payment.reference]))
        payment.refresh_from_db()
        self.assertEqual(payment.status, "paid")
        self.assertIsNotNone(payment.paid_at)
        self.assertTrue(RenewalApplication.objects.get().is_paid)
        self.assertContains(self.client.get(reverse("payments:return", args=[payment.reference])), "Payment received")
        # Can't pay twice
        self.start()
        self.assertEqual(Payment.objects.count(), 1)

    def test_declined_payment(self):
        self.start()
        payment = Payment.objects.get()
        self.client.post(reverse("payments:mock_checkout", args=[payment.reference]), {"action": "decline"})
        payment.refresh_from_db()
        self.assertEqual(payment.status, "failed")
        self.assertFalse(self.app.is_paid)

    def test_other_user_cannot_pay_or_view(self):
        User.objects.create_user("x@example.com", "x@example.com", PASSWORD)
        c2 = self.client_class()
        c2.login(username="x@example.com", password=PASSWORD)
        self.assertEqual(self.start(c2).status_code, 404)
        self.start()
        payment = Payment.objects.get()
        self.assertEqual(c2.get(reverse("payments:return", args=[payment.reference])).status_code, 404)
        self.assertEqual(c2.get(reverse("payments:mock_checkout", args=[payment.reference])).status_code, 404)

    def _webhook(self, payment, **override):
        fields = {"reference": payment.reference, "status": "paid", "amount": str(payment.amount),
                  "currency": "USD", "provider_reference": "SIM-1"}
        fields["signature"] = sign(fields)
        fields.update(override)
        return self.client_class().post(reverse("payments:notify", args=["mock"]), fields)

    def test_webhook_rejects_bad_signature(self):
        self.start()
        payment = Payment.objects.get()
        r = self._webhook(payment, signature="forged")
        self.assertEqual(r.status_code, 400)
        payment.refresh_from_db()
        self.assertEqual(payment.status, "pending")

    def test_webhook_rejects_tampered_amount(self):
        self.start()
        payment = Payment.objects.get()
        r = self._webhook(payment, amount="1.00")  # signature no longer matches
        self.assertEqual(r.status_code, 400)

    def test_webhook_amount_mismatch_marks_failed(self):
        self.start()
        payment = Payment.objects.get()
        fields = {"reference": payment.reference, "status": "paid", "amount": "1.00",
                  "currency": "USD", "provider_reference": "SIM-1"}
        fields["signature"] = sign(fields)
        self.client_class().post(reverse("payments:notify", args=["mock"]), fields)
        payment.refresh_from_db()
        self.assertEqual(payment.status, "failed")

    def test_webhook_is_idempotent(self):
        self.start()
        payment = Payment.objects.get()
        self.assertEqual(self._webhook(payment).status_code, 200)
        self.assertEqual(self._webhook(payment).status_code, 200)
        self.assertEqual(self.app.events.filter(message__startswith="Payment").count(), 1)

    @override_settings(PAYMENTS_ALLOW_MOCK=False)
    def test_simulator_disabled_in_production(self):
        r = self.start()
        self.assertRedirects(r, reverse("passports:detail", args=[self.app.reference]))
        self.assertEqual(Payment.objects.count(), 0)

    @override_settings(PAYMENT_GATEWAY="cbz", CBZ={"BASE_URL": "", "MERCHANT_ID": "", "API_KEY": "", "WEBHOOK_SECRET": "", "TIMEOUT": 5})
    def test_unconfigured_cbz_fails_gracefully(self):
        r = self.start()
        self.assertRedirects(r, reverse("passports:detail", args=[self.app.reference]))
