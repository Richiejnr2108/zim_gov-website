"""
CBZ Bank payment adapter - SKELETON, to be completed in a later stage.

What's needed from CBZ before this can go live
----------------------------------------------
* A merchant account and the merchant integration / e-commerce API documentation.
* Sandbox credentials: merchant ID, API key and webhook (callback) signing secret.
* The exact endpoint paths, request/response field names and the signature
  scheme they use for callbacks.

Set them as environment variables (never commit them):
    PAYMENT_GATEWAY=cbz
    CBZ_BASE_URL=https://<sandbox host given by CBZ>
    CBZ_MERCHANT_ID=...
    CBZ_API_KEY=...
    CBZ_WEBHOOK_SECRET=...

Everything marked TODO(CBZ) below is a placeholder shaped like a typical
hosted-checkout API. Replace the paths and field names with the ones in
CBZ's documentation; the rest of the site (views, models, tests) won't need
to change because it only talks to the PaymentGateway interface.
"""
import json
import urllib.error
import urllib.request
from decimal import Decimal, InvalidOperation

from django.conf import settings

from .base import (
    CheckoutSession, GatewayError, InvalidSignature, Notification, PaymentGateway, hmac_sha256, signatures_match,
)

# TODO(CBZ): map CBZ's status codes onto ours.
STATUS_MAP = {
    "SUCCESS": "paid",
    "PAID": "paid",
    "FAILED": "failed",
    "DECLINED": "failed",
    "CANCELLED": "cancelled",
    "PENDING": "pending",
}


class CBZGateway(PaymentGateway):
    name = "cbz"

    def __init__(self):
        cfg = settings.CBZ
        missing = [k for k in ("BASE_URL", "MERCHANT_ID", "API_KEY", "WEBHOOK_SECRET") if not cfg.get(k)]
        if missing:
            raise GatewayError(f"CBZ gateway is not configured (missing: {', '.join(missing)}).")
        self.cfg = cfg

    def _post(self, path, payload):
        req = urllib.request.Request(
            self.cfg["BASE_URL"].rstrip("/") + path,
            data=json.dumps(payload).encode(),
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "Authorization": f"Bearer {self.cfg['API_KEY']}",  # TODO(CBZ): confirm auth scheme
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.cfg["TIMEOUT"]) as resp:
                return json.loads(resp.read().decode())
        except (urllib.error.URLError, ValueError) as exc:
            raise GatewayError(f"CBZ request failed: {exc}") from exc

    def create_checkout(self, payment, *, return_url, notify_url):
        # TODO(CBZ): endpoint path and field names.
        data = self._post("/checkout/sessions", {
            "merchantId": self.cfg["MERCHANT_ID"],
            "merchantReference": payment.reference,
            "amount": str(payment.amount),
            "currency": payment.currency,
            "description": f"Passport renewal {payment.application.reference}",
            "returnUrl": return_url,
            "callbackUrl": notify_url,
        })
        url = data.get("checkoutUrl") or data.get("redirectUrl")
        if not url or not url.startswith("https://"):
            raise GatewayError("CBZ did not return a valid checkout URL.")
        return CheckoutSession(redirect_url=url, provider_reference=data.get("transactionId", ""), raw=data)

    def parse_notification(self, request):
        # TODO(CBZ): header name and exactly what is signed (raw body is the usual choice).
        body = request.body.decode()
        received = request.headers.get("X-CBZ-Signature", "")
        if not signatures_match(hmac_sha256(self.cfg["WEBHOOK_SECRET"], body), received):
            raise InvalidSignature("CBZ signature mismatch")
        try:
            data = json.loads(body)
            amount = Decimal(str(data["amount"]))
        except (ValueError, KeyError, InvalidOperation) as exc:
            raise InvalidSignature(f"Malformed CBZ notification: {exc}") from exc
        return Notification(
            payment_reference=data.get("merchantReference", ""),
            status=STATUS_MAP.get(str(data.get("status", "")).upper(), "pending"),
            amount=amount,
            currency=data.get("currency", ""),
            provider_reference=data.get("transactionId", ""),
            raw=data,
        )

    def query_status(self, payment):
        # TODO(CBZ): status enquiry endpoint.
        data = self._post("/checkout/status", {
            "merchantId": self.cfg["MERCHANT_ID"],
            "merchantReference": payment.reference,
        })
        try:
            amount = Decimal(str(data["amount"]))
        except (KeyError, InvalidOperation):
            return None
        return Notification(
            payment_reference=payment.reference,
            status=STATUS_MAP.get(str(data.get("status", "")).upper(), "pending"),
            amount=amount, currency=data.get("currency", ""),
            provider_reference=data.get("transactionId", ""), raw=data,
        )
