from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from chatbot.knowledge import FEES, PROCESSING_TIMES
from passports.models import PassportOffice, RenewalApplication

from .cookies import OPTIONAL_CATEGORIES, THEME_COOKIE, has_consent, read_consent, write_consent
from .models import CarouselSlide, FaqItem, Notice, Page


def _safe_next(request, fallback="core:home"):
    nxt = request.POST.get("next") or request.META.get("HTTP_REFERER")
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return redirect(nxt)
    return redirect(fallback)


def home(request):
    services = [
        {"key": key, "label": label, "fee": FEES[key], "time": PROCESSING_TIMES[key]}
        for key, label in RenewalApplication.ServiceType.choices
    ]
    return render(request, "core/home.html", {
        "slides": CarouselSlide.objects.live(),
        "notices": Notice.objects.live()[:3],
        "faqs": FaqItem.objects.live().filter(show_on_home=True)[:6],
        "services": services,
        "office_count": PassportOffice.objects.filter(is_active=True).count(),
    })


SERVICE_LINKS = [
    ("Renew an expired passport", "passports:apply", "renew apply application form expired passport new"),
    ("Requirements, fees and photo rules", "passports:requirements", "requirements documents fees cost price photo picture offices"),
    ("Track an application", "passports:track", "track status progress reference check"),
    ("My applications and payments", "accounts:dashboard", "pay payment fee account dashboard my applications"),
    ("Contact and passport offices", "core:contact", "contact office offices address phone hours lost stolen"),
    ("Frequently asked questions", "core:faq", "faq help questions"),
    ("Cookie settings", "core:cookies", "cookies privacy settings"),
]


def search(request):
    from django.db.models import Q
    from django.urls import reverse

    q = request.GET.get("q", "").strip()[:100]
    results = []
    if q:
        terms = q.lower().split()
        for title, url_name, keywords in SERVICE_LINKS:
            haystack = f"{title.lower()} {keywords}"
            if any(t in haystack for t in terms):
                results.append({"title": title, "url": reverse(url_name), "kind": "Service", "summary": ""})
        for p in Page.objects.live().filter(Q(title__icontains=q) | Q(body__icontains=q) | Q(summary__icontains=q)):
            results.append({"title": p.title, "url": p.get_absolute_url(), "kind": "Page", "summary": p.summary})
        for f in FaqItem.objects.live().filter(Q(question__icontains=q) | Q(answer__icontains=q)):
            results.append({"title": f.question, "url": reverse("core:faq"), "kind": "FAQ", "summary": f.answer})
        for n in Notice.objects.live().filter(Q(title__icontains=q) | Q(body__icontains=q)):
            results.append({"title": n.title, "url": reverse("core:notices"), "kind": "News", "summary": n.body})
    return render(request, "core/search.html", {"q": q, "results": results})


def page(request, slug):
    obj = get_object_or_404(Page.objects.live(), slug=slug)
    return render(request, "core/page.html", {"page": obj})


def faq(request):
    return render(request, "core/faq.html", {"faqs": FaqItem.objects.live()})


def notices(request):
    return render(request, "core/notices.html", {"notices": Notice.objects.live()})


def contact(request):
    offices = PassportOffice.objects.filter(is_active=True)
    return render(request, "core/contact.html", {"offices": offices})


def cookie_settings(request):
    consent = read_consent(request) or set()
    if request.method == "POST":
        accepted = {c for c in OPTIONAL_CATEGORIES if request.POST.get(c) == "on"}
        response = redirect("core:cookies")
        write_consent(response, accepted)
        messages.success(request, "Your cookie settings have been saved.")
        return response
    categories = [
        {"key": k, "description": v, "checked": k in consent} for k, v in OPTIONAL_CATEGORIES.items()
    ]
    return render(request, "core/cookies.html", {"categories": categories})


@require_POST
def cookie_consent(request):
    """Quick choice from the banner: accept all or reject optional cookies."""
    accepted = set(OPTIONAL_CATEGORIES) if request.POST.get("choice") == "accept" else set()
    response = _safe_next(request)
    return write_consent(response, accepted)


@require_POST
def set_theme(request):
    theme = request.POST.get("theme")
    response = _safe_next(request)
    if theme in ("light", "dark") and has_consent(request, "preferences"):
        response.set_cookie(THEME_COOKIE, theme, max_age=365 * 24 * 3600, samesite="Lax",
                            secure=request.is_secure(), httponly=True)
    return response


def error_404(request, exception):
    return render(request, "404.html", status=404)


def error_403(request, exception=None):
    return render(request, "403.html", status=403)


def error_500(request):
    return render(request, "500.html", status=500)
