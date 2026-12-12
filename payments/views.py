import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from passports.models import RenewalApplication

from .gateways import GatewayError, InvalidSignature, get_gateway
from .gateways import mock as mock_gateway
from .models import Payment
from .services import apply_notification, start_payment

log = logging.getLogger(__name__)


@login_required
@require_POST
def start(request, reference):
    application = get_object_or_404(RenewalApplication, reference=reference, applicant=request.user)
    if not application.can_pay:
        messages.info(request, "This application doesn't need a payment right now.")
        return redirect("passports:detail", reference=reference)
    try:
        _payment, redirect_url = start_payment(request, application)
    except GatewayError as exc:
        log.exception("Could not start payment for %s", reference)
        messages.error(request, f"Online payment is unavailable right now. Please try again later. ({exc})")
        return redirect("passports:detail", reference=reference)
    return redirect(redirect_url)


@login_required
def payment_return(request, reference):
    payment = get_object_or_404(Payment.objects.select_related("application"), reference=reference, user=request.user)
    if payment.status == Payment.Status.PENDING:
        # Webhook may not have arrived yet - ask the provider directly.
        try:
            note = get_gateway(payment.provider).query_status(payment)
            if note:
                payment = apply_notification(note, payment.provider) or payment
        except GatewayError:
            log.warning("Status query failed for %s", reference)
    return render(request, "payments/return.html", {"payment": payment})


@csrf_exempt  # server-to-server call from the bank; authenticity is checked via its signature
@require_POST
def notify(request, provider):
    try:
        gateway = get_gateway(provider)
        note = gateway.parse_notification(request)
    except InvalidSignature:
        log.warning("Rejected payment notification with invalid signature from %s", request.META.get("REMOTE_ADDR"))
        return HttpResponseBadRequest("invalid signature")
    except GatewayError:
        raise Http404
    apply_notification(note, gateway.name)
    return HttpResponse("OK")


# ---------------------------------------------------------------------------
# Development simulator pages (only when PAYMENTS_ALLOW_MOCK is on)
# ---------------------------------------------------------------------------

@login_required
def mock_checkout(request, reference):
    if not settings.PAYMENTS_ALLOW_MOCK:
        raise Http404
    payment = get_object_or_404(
        Payment.objects.select_related("application"), reference=reference, user=request.user, provider="mock",
    )
    if payment.status != Payment.Status.PENDING:
        return redirect("payments:return", reference=reference)
    if request.method == "POST":
        outcome = {"pay": "paid", "decline": "failed"}.get(request.POST.get("action"), "cancelled")
        fields = {
            "reference": payment.reference, "status": outcome, "amount": str(payment.amount),
            "currency": payment.currency, "provider_reference": payment.provider_reference,
        }
        fields["signature"] = mock_gateway.sign(fields)
        # Simulate the bank's signed server-to-server webhook through the same checks.
        apply_notification(mock_gateway.MockGateway().verify(fields), "mock")
        return redirect("payments:return", reference=reference)
    return render(request, "payments/mock_checkout.html", {"payment": payment})
