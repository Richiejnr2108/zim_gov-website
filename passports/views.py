import mimetypes
from pathlib import Path

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET

from accounts.models import Profile
from chatbot.knowledge import FEES, PROCESSING_TIMES

from .forms import OfficerUpdateForm, RenewalApplicationForm, TrackApplicationForm
from .models import ApplicationEvent, PassportOffice, RenewalApplication

DOCUMENT_FIELDS = {"photo", "old_passport_scan", "national_id_scan"}


def requirements(request):
    offices = PassportOffice.objects.filter(is_active=True)
    services = [
        (label, FEES[key], PROCESSING_TIMES[key])
        for key, label in RenewalApplication.ServiceType.choices
    ]
    return render(request, "passports/requirements.html", {"offices": offices, "services": services})


@login_required
def apply(request):
    if request.method == "POST":
        form = RenewalApplicationForm(request.POST, request.FILES)
        if form.is_valid():
            with transaction.atomic():
                application = form.save(commit=False)
                application.applicant = request.user
                application.save()
                ApplicationEvent.objects.create(
                    application=application, actor=request.user,
                    to_status=application.status, message="Application submitted online",
                )
            request.session["last_application"] = application.reference
            return redirect("passports:success", reference=application.reference)
        messages.error(request, "Please correct the errors highlighted below.")
    else:
        # Pre-fill from the account so citizens don't type the same things twice.
        user = request.user
        profile = Profile.objects.filter(user=user).first()
        form = RenewalApplicationForm(initial={
            "first_names": user.first_name,
            "surname": user.last_name,
            "email": user.email,
            "phone": profile.phone if profile else "",
            "national_id_number": profile.national_id_number if profile else "",
        })
    return render(request, "passports/apply.html", {"form": form})


@login_required
def success(request, reference):
    application = get_object_or_404(RenewalApplication, reference=reference, applicant=request.user)
    return render(request, "passports/success.html", {"application": application})


def _get_viewable(request, reference):
    application = get_object_or_404(
        RenewalApplication.objects.select_related("collection_office", "applicant").prefetch_related("payments", "events"),
        reference=reference,
    )
    if not application.can_be_viewed_by(request.user):
        # 404 rather than 403 so references can't be probed.
        raise Http404
    return application


@login_required
def application_detail(request, reference):
    application = _get_viewable(request, reference)
    return render(request, "passports/detail.html", {"application": application})


@login_required
@require_GET
def document(request, reference, field):
    """Serve an uploaded ID document only to its owner or a passport officer."""
    if field not in DOCUMENT_FIELDS:
        raise Http404
    application = _get_viewable(request, reference)
    f = getattr(application, field)
    if not f:
        raise Http404
    try:
        handle = f.open("rb")
    except FileNotFoundError:
        raise Http404
    content_type = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
    response = FileResponse(handle, content_type=content_type, filename=Path(f.name).name)
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response


def track(request):
    """Quick lookup without signing in: needs both the reference and the national ID."""
    application = None
    form = TrackApplicationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        application = RenewalApplication.objects.filter(
            reference=form.cleaned_data["reference"],
            national_id_number=form.cleaned_data["national_id_number"],
        ).select_related("collection_office").first()
        if application is None:
            messages.error(
                request,
                "No application matches that reference and ID number. Check both and try again.",
            )
    return render(request, "passports/track.html", {"form": form, "application": application})


# ---------------------------------------------------------------------------
# Officer portal (requires the "Passport Officers" role or superuser)
# ---------------------------------------------------------------------------

@permission_required("passports.view_renewalapplication", raise_exception=True)
def officer_queue(request):
    qs = RenewalApplication.objects.select_related("collection_office").prefetch_related("payments")
    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    if q:
        qs = qs.filter(
            Q(reference__icontains=q) | Q(surname__icontains=q) | Q(first_names__icontains=q)
            | Q(national_id_number__icontains=q) | Q(old_passport_number__icontains=q)
        )
    if status in RenewalApplication.Status.values:
        qs = qs.filter(status=status)
    page = Paginator(qs, 20).get_page(request.GET.get("page"))
    counts = {s: RenewalApplication.objects.filter(status=s).count() for s in RenewalApplication.Status.values}
    return render(request, "passports/officer_queue.html", {
        "page": page, "q": q, "status": status,
        "statuses": [(v, l, counts[v]) for v, l in RenewalApplication.Status.choices],
    })


@permission_required("passports.view_renewalapplication", raise_exception=True)
def officer_detail(request, reference):
    application = _get_viewable(request, reference)
    form = OfficerUpdateForm(request.POST or None, instance=application)
    if request.method == "POST":
        if not request.user.has_perm("passports.change_renewalapplication"):
            raise PermissionDenied
        old_status = RenewalApplication.objects.values_list("status", flat=True).get(pk=application.pk)
        if form.is_valid():
            with transaction.atomic():
                form.save()
                if old_status != application.status:
                    ApplicationEvent.objects.create(
                        application=application, actor=request.user,
                        from_status=old_status, to_status=application.status,
                        message=f"Status changed to {application.get_status_display()}",
                    )
                elif form.changed_data:
                    ApplicationEvent.objects.create(
                        application=application, actor=request.user,
                        message="Application details updated by passport office",
                    )
            messages.success(request, f"{application.reference} updated.")
            return redirect("passports:officer_detail", reference=application.reference)
    return render(request, "passports/officer_detail.html", {"application": application, "form": form})
