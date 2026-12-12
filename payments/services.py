import logging

from django.conf import settings
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from passports.models import ApplicationEvent

from .gateways import get_gateway
from .models import Payment

log = logging.getLogger(__name__)


def start_payment(request, application):
    """Create a Payment and register it with the gateway. Returns the Payment."""
    gateway = get_gateway()
    with transaction.atomic():
        # Abandon earlier unfinished attempts so only one can ever complete.
        application.payments.filter(status=Payment.Status.PENDING).update(status=Payment.Status.CANCELLED)
        payment = Payment.objects.create(
            application=application,
            user=request.user,
            amount=application.fee_amount,  # always computed server-side
            currency=settings.PAYMENT_CURRENCY,
            provider=gateway.name,
        )
    session = gateway.create_checkout(
        payment,
        return_url=request.build_absolute_uri(reverse("payments:return", args=[payment.reference])),
        notify_url=request.build_absolute_uri(reverse("payments:notify", args=[gateway.name])),
    )
    payment.checkout_url = session.redirect_url if session.redirect_url.startswith("http") else ""
    payment.provider_reference = session.provider_reference
    payment.raw_response = session.raw
    payment.save(update_fields=["checkout_url", "provider_reference", "raw_response", "updated_at"])
    return payment, session.redirect_url


def apply_notification(notification, provider):
    """Apply a verified gateway notification. Safe to call more than once (idempotent)."""
    with transaction.atomic():
        payment = (
            Payment.objects.select_for_update()
            .select_related("application")
            .filter(reference=notification.payment_reference, provider=provider)
            .first()
        )
        if payment is None:
            log.warning("Payment notification for unknown reference %s", notification.payment_reference)
            return None
        if payment.status == Payment.Status.PAID:
            return payment  # already done; ignore duplicates
        if notification.status == Payment.Status.PAID and (
            notification.amount != payment.amount or notification.currency != payment.currency
        ):
            log.error("Amount mismatch on %s: expected %s %s, got %s %s", payment.reference,
                      payment.currency, payment.amount, notification.currency, notification.amount)
            payment.status = Payment.Status.FAILED
            payment.raw_response = notification.raw
            payment.save(update_fields=["status", "raw_response", "updated_at"])
            return payment
        if notification.status not in Payment.Status.values:
            return payment

        payment.status = notification.status
        payment.raw_response = notification.raw
        if notification.provider_reference:
            payment.provider_reference = notification.provider_reference
        if payment.status == Payment.Status.PAID:
            payment.paid_at = timezone.now()
            ApplicationEvent.objects.create(
                application=payment.application,
                message=f"Payment of {payment.currency} {payment.amount} received ({payment.reference})",
            )
        payment.save()
        return payment
