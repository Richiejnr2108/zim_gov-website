from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from chatbot.knowledge import FEES, PROCESSING_TIMES

from .forms import RenewalApplicationForm, TrackApplicationForm
from .models import PassportOffice, RenewalApplication


def home(request):
    return render(request, "passports/home.html")


def requirements(request):
    offices = PassportOffice.objects.filter(is_active=True)
    services = [
        (label, FEES[key], PROCESSING_TIMES[key])
        for key, label in RenewalApplication.ServiceType.choices
    ]
    return render(request, "passports/requirements.html", {"offices": offices, "services": services})


def apply(request):
    if request.method == "POST":
        form = RenewalApplicationForm(request.POST, request.FILES)
        if form.is_valid():
            application = form.save()
            # Remember which application this browser submitted, so the
            # confirmation page can't be used to browse other people's records.
            request.session["last_application"] = application.reference
            return redirect("passports:success", reference=application.reference)
        messages.error(request, "Please correct the errors highlighted below.")
    else:
        form = RenewalApplicationForm()
    return render(request, "passports/apply.html", {"form": form})


def success(request, reference):
    if request.session.get("last_application") != reference:
        return redirect("passports:track")
    application = get_object_or_404(RenewalApplication, reference=reference)
    return render(request, "passports/success.html", {"application": application})


def track(request):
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
