"""
Payment gateway interface.

Every provider (the development simulator now, CBZ Bank later) implements
the same three methods, so the rest of the site never needs to know which
bank is behind the "Pay now" button.

Flow
----
1. ``create_checkout``   - we register the payment with the provider and get
                           back a URL of their hosted payment page.
2. The citizen pays on the provider's page (card details never touch our server).
3. ``parse_notification`` - the provider calls our webhook server-to-server;
                           we verify the signature and update the Payment.
4. The citizen is redirected back to our "return" page. If the webhook hasn't
   arrived yet, ``query_status`` asks the provider directly.
"""
import hashlib
import hmac
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from decimal import Decimal


@dataclass
class CheckoutSession:
    redirect_url: str
    provider_reference: str = ""
    raw: dict = field(default_factory=dict)


@dataclass
class Notification:
    payment_reference: str
    status: str  # one of Payment.Status values
    amount: Decimal
    currency: str
    provider_reference: str = ""
    raw: dict = field(default_factory=dict)


class GatewayError(Exception):
    """Provider unreachable or returned an error."""


class InvalidSignature(Exception):
    """Notification failed authenticity checks - never trust its contents."""


def hmac_sha256(secret: str, message: str) -> str:
    return hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()


def signatures_match(expected: str, received: str) -> bool:
    return hmac.compare_digest(expected or "", received or "")


class PaymentGateway(ABC):
    name = "base"

    @abstractmethod
    def create_checkout(self, payment, *, return_url: str, notify_url: str) -> CheckoutSession:
        ...

    @abstractmethod
    def parse_notification(self, request) -> Notification:
        """Verify and decode a webhook request. Raise InvalidSignature if it's not genuine."""

    def query_status(self, payment):
        """Optionally ask the provider for the latest status. Return a Notification or None."""
        return None
