"""
Cookie consent, modelled on EU (ePrivacy/GDPR) practice used by European
passport portals:

* Strictly necessary cookies (session, CSRF, the consent cookie itself) are
  always set - the site can't work without them.
* Optional categories are OFF until the visitor opts in.
* The choice is stored for a year and can be changed at any time from
  the "Cookie settings" page linked in the footer.
"""
from django.conf import settings

OPTIONAL_CATEGORIES = {
    "preferences": "Remember your display choices, such as dark mode.",
    "analytics": "Anonymous statistics that help us improve the service. (Not in use yet.)",
}

CONSENT_VERSION = "1"
THEME_COOKIE = "zg_theme"


def read_consent(request):
    """Return None if the visitor hasn't chosen yet, else a set of accepted categories."""
    raw = request.COOKIES.get(settings.COOKIE_CONSENT_NAME)
    if not raw or ":" not in raw:
        return None
    version, _, cats = raw.partition(":")
    if version != CONSENT_VERSION:
        return None  # policy changed: ask again
    return {c for c in cats.split(",") if c in OPTIONAL_CATEGORIES}


def write_consent(response, accepted):
    accepted = sorted(c for c in accepted if c in OPTIONAL_CATEGORIES)
    response.set_cookie(
        settings.COOKIE_CONSENT_NAME,
        f"{CONSENT_VERSION}:{','.join(accepted)}",
        max_age=settings.COOKIE_CONSENT_MAX_AGE,
        secure=settings.SESSION_COOKIE_SECURE,
        httponly=True,
        samesite="Lax",
    )
    if "preferences" not in accepted:
        response.delete_cookie(THEME_COOKIE)
    return response


def has_consent(request, category):
    consent = read_consent(request)
    return bool(consent and category in consent)
