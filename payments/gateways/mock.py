"""
Development payment simulator.

Behaves like a bank's hosted checkout so the full flow (redirect -> pay ->
signed webhook -> return page) can be built and tested before the CBZ
merchant account exists. Disabled automatically when DEBUG is off
(see PAYMENTS_ALLOW_MOCK).
"""
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.urls import reverse

from .base import CheckoutSession, InvalidSignature, Notification, PaymentGateway, hmac_sha256, signatures_match


def canonical(fields):
    return "|".join(str(fields.get(k, "")) for k in ("reference", "status", "amount", "currency", "provider_reference"))


def sign(fields):
    return hmac_sha256(settings.MOCK_GATEWAY_SECRET, canonical(fields))


class MockGateway(PaymentGateway):
    name = "mock"

    def create_checkout(self, payment, *, return_url, notify_url):
        return CheckoutSession(
            redirect_url=reverse("payments:mock_checkout", args=[payment.reference]),
            provider_reference=f"SIM-{payment.reference}",
        )

    def parse_notification(self, request):
        return self.verify(request.POST)

    def verify(self, data):
        fields = {k: data.get(k, "") for k in ("reference", "status", "amount", "currency", "provider_reference")}
        if not signatures_match(sign(fields), data.get("signature", "")):
            raise InvalidSignature("Bad simulator signature")
        try:
            amount = Decimal(fields["amount"])
        except InvalidOperation:
            raise InvalidSignature("Bad amount")
        return Notification(
            payment_reference=fields["reference"], status=fields["status"], amount=amount,
            currency=fields["currency"], provider_reference=fields["provider_reference"], raw=fields,
        )
